"""Local captive-portal and subscription management application."""
import logging
import secrets
import time
from collections import defaultdict, deque
from logging.handlers import RotatingFileHandler
from flask import Flask, redirect, session, request, jsonify
from werkzeug.security import generate_password_hash
from config import Config
from database import connect, init_db
from routes.customer import bp as customer_bp
from routes.admin import bp as admin_bp
from services import subscription
from services.network import get_network


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    production = __import__("os").getenv("APP_ENV", "development") == "production"
    if production and (app.config["SECRET_KEY"] == "dev-only-change-me" or len(app.config["SECRET_KEY"]) < 32):
        raise RuntimeError("Production requires APP_SECRET_KEY with at least 32 characters")
    init_db(app)
    with app.app_context():
        db = connect()
        if not db.execute("SELECT 1 FROM admins LIMIT 1").fetchone():
            password = app.config["ADMIN_PASSWORD"] or secrets.token_urlsafe(18)
            # Flask and expiry_worker can initialize together and both observe
            # an empty table. Let the unique username constraint make this
            # bootstrap insert idempotent instead of crashing one process.
            inserted = db.execute("INSERT OR IGNORE INTO admins(username,password_hash,created_at) VALUES(?,?,?)", (app.config["ADMIN_USERNAME"], generate_password_hash(password), subscription.stamp())).rowcount
            db.commit()
            if inserted and not app.config["ADMIN_PASSWORD"]:
                app.logger.warning("Generated initial admin password (show once): %s", password)
        for key, value in (("wifi_name", app.config["WIFI_NAME"]), ("support_phone", app.config["SUPPORT_PHONE"]), ("support_email", app.config["SUPPORT_EMAIL"]), ("auto_resolve", "0"), ("allow_package_speed", "0"), ("auto_apply_network_settings", "1"), ("dns_primary", "1.1.1.1"), ("dns_secondary", "1.0.0.1"), ("family_safety_enabled", "0"), ("family_dns_primary", "1.1.1.3"), ("family_dns_secondary", "1.0.0.3")):
            db.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (key, value))
        db.commit()
        from services.credentials import migrate_legacy_router_secret
        migrate_legacy_router_secret(db)
        if production:
            router_settings = {row["key"]: row["value"] for row in db.execute("SELECT key,value FROM settings WHERE key IN ('router_mode','router_host','router_username','router_password','router_api_ssl')").fetchall()}
            if len(app.config["ROUTER_CREDENTIAL_KEY"]) < 32:
                raise RuntimeError("Production requires ROUTER_CREDENTIAL_KEY with at least 32 characters")
            if not all(router_settings.get(key) for key in ("router_mode", "router_host", "router_username", "router_password")) or router_settings.get("router_mode") != "mikrotik":
                raise RuntimeError("Production requires a configured MikroTik RouterOS REST connection")
            if router_settings.get("router_api_ssl", "1") != "1":
                raise RuntimeError("Production requires HTTPS for the RouterOS REST connection")
            if not router_settings["router_password"].startswith("enc:v1:"):
                raise RuntimeError("Production requires the stored RouterOS password to be encrypted")
            app.config["NETWORK_MODE"] = "mikrotik"
            saved = {row["key"]: row["value"] for row in db.execute("SELECT key,value FROM settings WHERE key IN ('package_paystack_secret_key','package_paystack_webhook_secret')").fetchall()}
            effective_package_key = saved.get("package_paystack_secret_key") or app.config["PAYSTACK_SECRET_KEY"]
            if app.config["PAYMENT_MODE"] == "live" and not effective_package_key.startswith("sk_live_"):
                raise RuntimeError("Live mode requires a Paystack live secret key (sk_live_…)")
            if not effective_package_key or not (saved.get("package_paystack_webhook_secret") or app.config["PAYSTACK_WEBHOOK_SECRET"]):
                raise RuntimeError("Production payments require package Paystack secret and webhook credentials in Settings or the server environment")
        elif app.config["PAYMENT_MODE"] == "live":
            saved_key = db.execute("SELECT value FROM settings WHERE key='package_paystack_secret_key'").fetchone()
            effective_key = (saved_key["value"] if saved_key else "") or app.config["PAYSTACK_SECRET_KEY"]
            if not effective_key.startswith("sk_live_"):
                app.config["PAYMENT_MODE"] = "test"
                app.logger.warning("PAYMENT_MODE=live was requested without a Paystack live secret key; using test payment mode for this development run.")
    log_dir = app.root_path + "/logs"
    import os
    os.makedirs(log_dir, exist_ok=True)
    try:
        handler = RotatingFileHandler(log_dir + "/app.log", maxBytes=1_000_000, backupCount=3)
        handler.setLevel(logging.INFO)
        app.logger.addHandler(handler)
    except OSError as exc:
        app.logger.warning("File logging unavailable; using the configured stream handler: %s", exc)
    app.register_blueprint(customer_bp)
    app.register_blueprint(admin_bp)

    @app.before_request
    def ensure_customer_does_not_enter_admin():
        if request.path.startswith("/admin") and request.path not in ("/admin/login",):
            return None
        return None

    @app.context_processor
    def shared_template_values():
        db = connect()
        values = {row["key"]: row["value"] for row in db.execute("SELECT key,value FROM settings").fetchall()}
        return {"app_name": values.get("business_name", app.config["APP_NAME"]), "wifi_name": values.get("wifi_name", app.config["WIFI_NAME"]), "support_phone": values.get("support_phone", app.config["SUPPORT_PHONE"]), "support_email": values.get("support_email", app.config["SUPPORT_EMAIL"]), "csrf_token": session.get("csrf", "")}

    @app.get("/health")
    def health():
        try:
            db_health = connect().execute("SELECT 1").fetchone()[0] == 1
            network_health = get_network().health_check()
        except Exception:
            app.logger.exception("Application dependency health check failed")
            return jsonify(ok=False, database_reachable=False, network_mode=app.config["NETWORK_MODE"], router_reachable=False, paystack_configured=bool(app.config["PAYSTACK_SECRET_KEY"])), 503
        healthy = db_health and bool(network_health.get("ok"))
        return jsonify(ok=healthy, database_reachable=db_health, network_mode=app.config["NETWORK_MODE"], router_reachable=bool(network_health.get("ok")), router=network_health, paystack_configured=bool(app.config["PAYSTACK_SECRET_KEY"])), (200 if healthy else 503)

    @app.cli.command("expire-subscriptions")
    def expire_subscriptions():
        subscription.enforce_expirations(get_network())
        print("Expired subscriptions processed")

    return app


app = create_app()

_requests = defaultdict(deque)


@app.before_request
def rate_limit_sensitive_routes():
    limits = {"/admin/login": (8, 300), "/api/payments": (5, 60), "/api/payments/claim": (5, 300), "/api/reconnect": (8, 60), "/admin/api/system-subscription/reconcile": (5, 300)}
    rule = limits.get(request.path)
    if not rule:
        return None
    limit, window = rule
    key = (request.remote_addr or "unknown", request.path)
    now = time.monotonic()
    bucket = _requests[key]
    while bucket and bucket[0] < now - window:
        bucket.popleft()
    if len(bucket) >= limit:
        return jsonify(error="Too many attempts. Please wait and try again."), 429
    bucket.append(now)
    return None

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(__import__("os").getenv("PORT", "5000")), debug=__import__("os").getenv("APP_ENV") == "development")
