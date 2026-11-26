from functools import wraps
from flask import Blueprint, abort, current_app, redirect, render_template, request, session, url_for, flash, jsonify
from werkzeug.security import check_password_hash, generate_password_hash
from flask import Response
import sqlite3
import csv
import io
import json
import math
import secrets
import re
from datetime import timedelta, datetime, timezone
from zoneinfo import ZoneInfo
from database import connect
from models import AuditLog, Package, PrivateOffer, Setting, Subscription
from repositories import get_repository
from services import subscription
from services import payment
from services.system_subscription import (
    local_time as system_subscription_time,
    reconcile_payment as reconcile_system_subscription_payment,
    verify_payment as verify_system_subscription_payment,
)
from services.network import get_network
from services.permissions import admin_request_permission, role_allows
from routes.customer import normalize_phone, parse_mpesa_message
from config import refresh_system_subscription_config

bp = Blueprint("admin", __name__, url_prefix="/admin")

MAINTENANCE_TABLES = (
    "network_sessions", "reconnection_codes", "payments", "subscriptions", "expenses",
    "devices", "customers", "packages", "private_offers", "webhook_events", "audit_logs", "settings",
    "system_subscription_payments", "admins",
)
RESET_TABLE_ORDER = (
    "network_sessions", "reconnection_codes", "payments", "subscriptions", "expenses",
    "devices", "customers", "packages", "private_offers", "webhook_events", "audit_logs", "settings",
)


def _system_subscription_status(db):
    refresh_system_subscription_config(current_app.config)
    row = db.execute("SELECT * FROM system_subscription WHERE id=1").fetchone()
    now = subscription.now()
    installed_at = system_subscription_time(row["installed_at"])
    trial_until = installed_at + timedelta(days=current_app.config["SYSTEM_FREE_DAYS"])
    paid_until = system_subscription_time(row["paid_until"]) if row["paid_until"] else None
    trial_active = now < trial_until
    paid_active = bool(paid_until and now < paid_until)
    active = trial_active or paid_active
    current_until = paid_until if paid_active else trial_until if trial_active else None
    days_remaining = max(0, math.ceil((current_until - now).total_seconds() / 86400)) if current_until else 0
    setting = db.execute("SELECT value FROM settings WHERE key='system_subscription_phone'").fetchone()
    latest = db.execute("SELECT reference,status,message,created_at,updated_at FROM system_subscription_payments ORDER BY id DESC LIMIT 1").fetchone()
    notifications = []
    if paid_active:
        notifications.append({"id": f"subscription:paid:{row['paid_until']}", "created_at": row["updated_at"], "type": "warning" if days_remaining <= 7 else "success", "title": "System subscription active", "message": f"Paid access ends {paid_until.strftime('%d %b %Y at %H:%M')} ({current_app.config['TIMEZONE']})."})
    elif trial_active:
        notifications.append({"id": f"subscription:trial:{row['installed_at']}", "created_at": row["installed_at"], "type": "info" if days_remaining > 3 else "warning", "title": "Free system period", "message": f"{days_remaining} free day(s) remain."})
    else:
        notifications.append({"id": f"subscription:expired:{row['installed_at']}:{row['paid_until']}", "created_at": row["updated_at"], "type": "error", "title": "System subscription expired", "message": "Pay for 30 days of access to unlock system content."})
    payment_rows = db.execute("SELECT reference,status,message,created_at,updated_at FROM system_subscription_payments ORDER BY id DESC LIMIT 30").fetchall()
    for item in payment_rows:
        if item["status"] not in ("pending", "failed", "success"):
            continue
        title, kind, fallback = {
            "pending": ("Payment pending", "info", "Approve the M-Pesa prompt to activate system access."),
            "failed": ("System payment failed", "error", "The system subscription payment was not completed."),
            "success": ("System payment received", "success", "The system subscription payment was verified."),
        }[item["status"]]
        notifications.append({"id": f"system-payment:{item['reference']}:{item['status']}", "created_at": item["updated_at"] or item["created_at"], "type": kind, "title": title, "message": item["message"] or fallback})
    if not all((current_app.config["SYSTEM_SUBSCRIPTION_PAYSTACK_SECRET_KEY"], current_app.config["SYSTEM_SUBSCRIPTION_PAYSTACK_PUBLIC_KEY"], current_app.config["SYSTEM_SUBSCRIPTION_PAYSTACK_WEBHOOK_SECRET"])):
        notifications.append({"id": "system-payment-setup:missing", "created_at": row["updated_at"], "type": "warning", "title": "System payment setup needed", "message": "Add the three separate system subscription Paystack credentials to .env."})
    read_row = db.execute("SELECT value FROM settings WHERE key='admin_notifications_read'").fetchone()
    try:
        read_ids = set(json.loads(read_row["value"])) if read_row else set()
    except (TypeError, ValueError):
        read_ids = set()
    notifications = sorted((item for item in notifications if item["id"] not in read_ids), key=lambda item: item.get("created_at") or "", reverse=True)[:10]
    return {
        "installed_at": row["installed_at"], "trial_until": trial_until.isoformat(timespec="seconds"),
        "paid_until": row["paid_until"], "free_days": current_app.config["SYSTEM_FREE_DAYS"],
        "amount": current_app.config["SYSTEM_SUBSCRIPTION_AMOUNT"], "phone": setting["value"] if setting else "",
        "paystack_configured": bool(current_app.config["SYSTEM_SUBSCRIPTION_PAYSTACK_SECRET_KEY"]),
        "public_key_configured": bool(current_app.config["SYSTEM_SUBSCRIPTION_PAYSTACK_PUBLIC_KEY"]),
        "webhook_secret_configured": bool(current_app.config["SYSTEM_SUBSCRIPTION_PAYSTACK_WEBHOOK_SECRET"]),
        "active": active, "locked": not active, "trial_active": trial_active,
        "days_remaining": days_remaining, "status": "active" if paid_active else "free" if trial_active else "expired",
        "latest_payment": dict(latest) if latest else None, "notifications": notifications,
    }


def ensure_default_membership(db, admin):
    """Assign a pre-tenant administrator to the migrated default tenant once."""
    exists = db.execute("SELECT 1 FROM tenant_memberships WHERE admin_id=? LIMIT 1", (admin["id"],)).fetchone()
    if exists:
        return
    db.execute(
        "INSERT OR IGNORE INTO tenant_memberships(tenant_id,admin_id,role,active,created_at) "
        "SELECT 1,id,'network_owner',active,created_at FROM admins WHERE id=?",
        (admin["id"],),
    )
    db.commit()


def active_tenant_membership():
    """Validate the signed session's tenant against its current membership."""
    admin_id = session.get("admin_id")
    tenant_id = session.get("tenant_id")
    if not admin_id or not tenant_id:
        return False
    row = connect().execute(
        "SELECT tm.role FROM tenant_memberships tm JOIN tenants t ON t.id=tm.tenant_id "
        "WHERE tm.admin_id=? AND tm.tenant_id=? AND tm.active=1 AND t.status='active'",
        (admin_id, tenant_id),
    ).fetchone()
    if not row:
        return False
    session["role"] = row["role"]
    return True


def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("admin_id"):
            return redirect(url_for("admin.login"))
        if not active_tenant_membership():
            session.clear()
            return redirect(url_for("admin.login"))
        if not role_allows(session.get("role"), admin_request_permission(request.path, request.method)):
            abort(403)
        if _system_subscription_status(connect())["locked"]:
            return "System subscription expired. Open the Next.js admin dashboard to renew access.", 402
        return fn(*args, **kwargs)
    return wrapped


@bp.route("/login", methods=["GET", "POST"])
def login():
    if "csrf" not in session:
        session["csrf"] = __import__("secrets").token_urlsafe(24)
    if request.method == "POST":
        if request.form.get("csrf") != session.get("csrf"):
            abort(403)
        db = connect()
        row = db.execute("SELECT * FROM admins WHERE username=? AND active=1", (request.form.get("username", ""),)).fetchone()
        if row and check_password_hash(row["password_hash"], request.form.get("password", "")):
            ensure_default_membership(db, row)
            membership = db.execute("SELECT tenant_id,role FROM tenant_memberships WHERE admin_id=? AND active=1 ORDER BY tenant_id LIMIT 1", (row["id"],)).fetchone()
            if not membership:
                flash("This administrator is not assigned to an active network", "error")
                return render_template("admin/login.html"), 403
            session.clear()
            session["admin_id"] = row["id"]
            session["tenant_id"] = membership["tenant_id"]
            session["role"] = membership["role"]
            session["csrf"] = __import__("secrets").token_urlsafe(24)
            return redirect(url_for("admin.dashboard"))
        flash("Username or password is incorrect", "error")
    return render_template("admin/login.html")


@bp.post("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("admin.login"))


@bp.before_request
def csrf_check():
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and request.endpoint != "admin.login":
        body = request.get_json(silent=True) or {}
        token = request.headers.get("X-CSRF-Token") or request.form.get("csrf") or body.get("csrf")
        is_api_login = request.endpoint == "admin.api_session" and request.method == "POST" and not session.get("admin_id")
        if (not is_api_login and not session.get("admin_id")):
            abort(403)
        if token != session.get("csrf"):
            if request.endpoint == "admin.api_session" and request.method == "POST":
                return jsonify(error="Your sign-in session expired. Please reload the page and try again."), 403
            abort(403)


def api_admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        from flask import jsonify
        if not session.get("admin_id"):
            return jsonify(error="Administrator sign-in required"), 401
        if not active_tenant_membership():
            session.clear()
            return jsonify(error="Administrator is not assigned to an active network"), 403
        permission = admin_request_permission(request.path, request.method)
        if not role_allows(session.get("role"), permission):
            return jsonify(error="This administrator role cannot perform that action"), 403
        allowed_while_locked = {
            "admin.api_system_subscription", "admin.api_system_subscription_charge",
            "admin.api_system_subscription_payment", "admin.api_system_subscription_reconcile",
            "admin.api_mark_system_notifications_read",
        }
        if request.endpoint not in allowed_while_locked and _system_subscription_status(connect())["locked"]:
            return jsonify(error="System subscription expired. Pay for system access to continue.", system_subscription_required=True), 402
        return fn(*args, **kwargs)
    return wrapped


@bp.post("/api/system-subscription/notifications/read")
@api_admin_required
def api_mark_system_notifications_read():
    body = request.get_json(silent=True) or {}
    ids = body.get("ids")
    if not isinstance(ids, list):
        return jsonify(error="Notification ids must be a list"), 400
    ids = [str(value)[:240] for value in ids if isinstance(value, str) and value.strip()][:50]
    db = connect()
    row = db.execute("SELECT value FROM settings WHERE key='admin_notifications_read'").fetchone()
    try:
        existing = json.loads(row["value"]) if row else []
    except (TypeError, ValueError):
        existing = []
    read_ids = list(dict.fromkeys([*(value for value in existing if isinstance(value, str)), *ids]))[-1000:]
    db.execute("INSERT INTO settings(key,value) VALUES('admin_notifications_read',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (json.dumps(read_ids),))
    db.commit()
    return jsonify(ok=True)


@bp.get("/api/system-subscription")
@api_admin_required
def api_system_subscription():
    refresh_system_subscription_config(current_app.config)
    db = connect()
    subscription.expire_pending_payments(db)
    unresolved = db.execute("""
        SELECT reference FROM system_subscription_payments
        WHERE status='pending'
           OR (status='failed' AND message LIKE 'Payment timed out after 4 minutes%'
               AND created_at>=?)
        ORDER BY id DESC LIMIT 10
    """, (subscription.stamp(subscription.now() - timedelta(hours=12)),)).fetchall()
    if unresolved and current_app.config["SYSTEM_SUBSCRIPTION_PAYSTACK_SECRET_KEY"]:
        # Keep checking recent timed-out attempts too: a late Paystack success
        # should activate the system automatically without requiring pasted SMS.
        for payment_row in unresolved:
            try:
                verify_system_subscription_payment(db, payment_row["reference"])
            except payment.PaystackError as exc:
                current_app.logger.info("System payment check is still pending: %s", exc)
            except Exception:
                current_app.logger.exception("Unexpected automatic system payment check failure")
    return jsonify(_system_subscription_status(db))


@bp.post("/api/system-subscription/charge")
@api_admin_required
def api_system_subscription_charge():
    refresh_system_subscription_config(current_app.config)
    db = connect()
    body = request.get_json(silent=True) or {}
    key = current_app.config["SYSTEM_SUBSCRIPTION_PAYSTACK_SECRET_KEY"]
    amount = current_app.config["SYSTEM_SUBSCRIPTION_AMOUNT"]
    if not key:
        return jsonify(error="System subscription Paystack credentials are not configured in .env"), 503
    if amount < 1:
        return jsonify(error="SYSTEM_SUBSCRIPTION_AMOUNT must be at least KES 1"), 503
    try:
        phone = normalize_phone(body.get("phone", ""))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    email_row = db.execute("SELECT value FROM settings WHERE key='support_email'").fetchone()
    email = ((email_row["value"] if email_row else "") or current_app.config["SUPPORT_EMAIL"]).strip()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        return jsonify(error="Set a valid support email in Portal details before starting system subscription payments"), 400
    now = subscription.stamp()
    reference = "SYS" + secrets.token_hex(6).upper()
    db.execute("INSERT INTO settings(key,value) VALUES('system_subscription_phone',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (phone,))
    db.execute("INSERT INTO system_subscription_payments(reference,phone,amount,status,message,created_at,updated_at) VALUES(?,?,?,'pending','Sending M-Pesa prompt',?,?)", (reference, phone, amount, now, now))
    db.commit()
    try:
        result = payment.charge(email, phone, amount, reference, {"purpose": "system_subscription"}, secret_key=key)
        message = result.get("display_text") or "Payment prompt sent. Approve it on your phone."
        db.execute("UPDATE system_subscription_payments SET provider_reference=?,message=?,updated_at=? WHERE reference=?", (str(result.get("id", "")), message, subscription.stamp(), reference))
        db.commit()
        subscription.expire_pending_payments(db)
        current = db.execute("SELECT status,message FROM system_subscription_payments WHERE reference=?", (reference,)).fetchone()
        return jsonify(reference=reference, status=current["status"], message=current["message"] or message), 202
    except payment.PaystackError as exc:
        state = "pending" if exc.uncertain else "failed"
        db.execute("UPDATE system_subscription_payments SET status=?,message=?,updated_at=? WHERE reference=?", (state, str(exc)[:240], subscription.stamp(), reference))
        db.commit()
        if exc.uncertain:
            subscription.expire_pending_payments(db)
            current = db.execute("SELECT status,message FROM system_subscription_payments WHERE reference=?", (reference,)).fetchone()
            return jsonify(reference=reference, status=current["status"], message=current["message"] or "We are checking the payment request. Keep this page open."), 202
        return jsonify(error=str(exc)), 502
    except Exception as exc:
        db.execute("UPDATE system_subscription_payments SET status='failed',message=?,updated_at=? WHERE reference=?", (str(exc)[:240], subscription.stamp(), reference))
        db.commit()
        current_app.logger.exception("System subscription charge failed")
        return jsonify(error="The system payment prompt could not be started"), 502


@bp.get("/api/system-subscription/payment/<reference>")
@api_admin_required
def api_system_subscription_payment(reference):
    db = connect()
    try:
        status, message = verify_system_subscription_payment(db, reference)
    except payment.PaystackError as exc:
        current_app.logger.warning("System payment verification failed: %s", exc)
        current = db.execute("SELECT status,message FROM system_subscription_payments WHERE reference=?", (reference,)).fetchone()
        if current:
            return jsonify(status=current["status"], message=current["message"] or str(exc), payment_status=current["status"], payment_reference=reference)
        return jsonify(error="System payment not found"), 404
    except Exception:
        current_app.logger.exception("Unexpected system payment verification failure for reference %s", reference)
        current = db.execute("SELECT status,message FROM system_subscription_payments WHERE reference=?", (reference,)).fetchone()
        if current:
            return jsonify(status=current["status"], message=current["message"] or "Payment is still being checked.", payment_status=current["status"], payment_reference=reference)
        return jsonify(error="System payment not found"), 404
    if status == "not_found":
        return jsonify(error=message), 404
    if status == "unconfigured":
        return jsonify(error=message), 503
    if status != "success":
        return jsonify(status=status, message=message, payment_status=status, payment_reference=reference)
    result = _system_subscription_status(db)
    result.update(payment_status="success", payment_reference=reference, payment_message=message)
    return jsonify(result)


@bp.post("/api/system-subscription/reconcile")
@api_admin_required
def api_system_subscription_reconcile():
    db = connect()
    body = request.get_json(silent=True) or {}
    try:
        phone = normalize_phone(body.get("phone", ""))
        receipt, amount_minor, sms_paid_at = parse_mpesa_message(body.get("message", ""))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400

    from services.system_subscription import recover_from_paystack
    try:
        # A locally started system charge has a known Paystack reference. Verify
        # that exact transaction first, using the supplied phone and SMS details;
        # this avoids depending on Paystack's transaction-list indexing for the
        # common case. Keep receipt search for payments without a matching local
        # charge, or where a different receipt was pasted.
        reference = str(body.get("reference") or "").strip()
        if reference:
            status, message = reconcile_system_subscription_payment(
                db, reference, receipt, phone, amount_minor, sms_paid_at
            )
            if status in ("success", "already_used"):
                result = _system_subscription_status(db)
                result.update(payment_status=status, payment_message=message)
                return jsonify(result)
        status, message = recover_from_paystack(db, receipt, phone, amount_minor, sms_paid_at)
    except payment.PaystackError as exc:
        current_app.logger.warning("Paystack system payment recovery failed: %s", exc)
        return jsonify(error="Paystack could not be checked right now. Please try again."), 503
    except Exception:
        current_app.logger.exception("Unexpected system payment recovery failure")
        return jsonify(error="We could not check this payment right now. Please try again."), 503
    if status == "success":
        result = _system_subscription_status(db)
        result.update(payment_status=status, payment_message=message)
        return jsonify(result)
    if status == "already_used":
        return jsonify(payment_status=status, message=message), 200
    status_code = 503 if status == "unconfigured" else 409 if status in ("ambiguous", "pending") else 404 if status == "not_found" else 400
    return jsonify(payment_status=status, error=message), status_code


@bp.get("/api/reports/payments.csv")
@api_admin_required
def api_payment_report():
    date_from, date_to, error = _report_date_range()
    if error:
        return jsonify(error=error), 400
    query = "SELECT COALESCE(NULLIF(p.mpesa_reference,''),p.reference),p.phone,p.package_name,p.amount,p.currency,p.provider,p.method,p.status,p.verified,p.created_at FROM payments p"
    params = ()
    if date_from:
        query += " WHERE date(p.created_at) BETWEEN ? AND ?"
        params = (date_from, date_to)
    rows = connect().execute(query + " ORDER BY p.id DESC", params).fetchall()
    output = io.StringIO(); writer = csv.writer(output)
    writer.writerow(["Reference", "Customer", "Package", "Amount", "Currency", "Provider", "Method", "Status", "Verified", "Created"])
    writer.writerows([tuple(r) for r in rows])
    filename = f"payment-report-{date_from}-to-{date_to}.csv" if date_from else "payment-report.csv"
    return Response(output.getvalue(), mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename={filename}"})


@bp.get("/api/reports/expenses.csv")
@api_admin_required
def api_expense_report():
    date_from, date_to, error = _report_date_range()
    if error:
        return jsonify(error=error), 400
    query = "SELECT expense_date,category,amount,notes,created_at FROM expenses"
    params = ()
    if date_from:
        query += " WHERE expense_date BETWEEN ? AND ?"
        params = (date_from, date_to)
    rows = connect().execute(query + " ORDER BY expense_date DESC,id DESC", params).fetchall()
    output = io.StringIO(); writer = csv.writer(output)
    writer.writerow(["Date", "Category", "Amount (KES)", "Notes", "Recorded"])
    writer.writerows([tuple(row) for row in rows])
    filename = f"expense-report-{date_from}-to-{date_to}.csv" if date_from else "expense-report.csv"
    return Response(output.getvalue(), mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename={filename}"})


def _report_date_range():
    date_from = request.args.get("from", "").strip()
    date_to = request.args.get("to", "").strip()
    if not date_from and not date_to:
        return "", "", None
    try:
        start = datetime.strptime(date_from, "%Y-%m-%d").date()
        end = datetime.strptime(date_to, "%Y-%m-%d").date()
    except ValueError:
        return "", "", "Choose a valid start and end date."
    if end < start:
        return "", "", "The end date must be the same as or after the start date."
    return date_from, date_to, None


@bp.get("/api/system-subscription/payments")
@api_admin_required
def api_system_subscription_payments():
    rows = connect().execute("SELECT id,reference,provider_reference,mpesa_reference,phone,amount,status,message,paid_at,created_at FROM system_subscription_payments ORDER BY id DESC").fetchall()
    return jsonify([dict(row) for row in rows])


@bp.get("/api/system-subscription/payments/<reference>/receipt")
@api_admin_required
def api_system_subscription_payment_receipt(reference):
    row = connect().execute("SELECT * FROM system_subscription_payments WHERE reference=?", (reference,)).fetchone()
    if not row:
        return jsonify(error="System payment not found"), 404
    return render_template("system_payment_receipt.html", payment=row)


@bp.get("/api/reports/system-payments.csv")
@api_admin_required
def api_system_payment_report():
    date_from, date_to, error = _report_date_range()
    if error:
        return jsonify(error=error), 400
    query = "SELECT reference,provider_reference,mpesa_reference,phone,amount,'KES',status,paid_at,created_at,message FROM system_subscription_payments"
    params = ()
    if date_from:
        query += " WHERE date(created_at) BETWEEN ? AND ?"
        params = (date_from, date_to)
    rows = connect().execute(query + " ORDER BY id DESC", params).fetchall()
    output = io.StringIO(); writer = csv.writer(output)
    writer.writerow(["Payment reference", "Paystack transaction", "M-Pesa receipt", "Phone", "Amount", "Currency", "Status", "Paid at", "Created", "Details"])
    writer.writerows([tuple(row) for row in rows])
    filename = f"system-payment-report-{date_from}-to-{date_to}.csv" if date_from else "system-payment-report.csv"
    return Response(output.getvalue(), mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename={filename}"})


@bp.route("/api/session", methods=["GET", "POST", "DELETE"])
def api_session():
    from flask import jsonify
    import secrets
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(24)
    if request.method == "GET":
        row = connect().execute("SELECT username FROM admins WHERE id=?", (session.get("admin_id", -1),)).fetchone()
        authenticated = bool(row and active_tenant_membership())
        return jsonify(authenticated=authenticated, csrf=session["csrf"], username=row["username"] if authenticated else "", tenant_id=session.get("tenant_id") if authenticated else None, role=session.get("role") if authenticated else None)
    if request.method == "DELETE":
        session.clear()
        return jsonify(ok=True)
    body = request.get_json(silent=True) or {}
    row = connect().execute("SELECT * FROM admins WHERE username=? AND active=1", (body.get("username", ""),)).fetchone()
    if not row or not check_password_hash(row["password_hash"], body.get("password", "")):
        return jsonify(error="Username or password is incorrect"), 401
    db = connect()
    ensure_default_membership(db, row)
    membership = db.execute("SELECT tenant_id,role FROM tenant_memberships WHERE admin_id=? AND active=1 ORDER BY tenant_id LIMIT 1", (row["id"],)).fetchone()
    if not membership:
        return jsonify(error="This administrator is not assigned to an active network"), 403
    session.clear()
    session["admin_id"] = row["id"]
    session["tenant_id"] = membership["tenant_id"]
    session["role"] = membership["role"]
    session["csrf"] = secrets.token_urlsafe(24)
    return jsonify(ok=True, csrf=session["csrf"], username=row["username"])


@bp.get("/api/<resource>")
@api_admin_required
def api_list(resource):
    from flask import jsonify
    if resource in ("offers", "packages"):
        repo = get_repository()
        offers = repo.list(PrivateOffer, order_by="speed_mbps")
        if resource == "offers":
            return jsonify([row.to_record() for row in offers])
        packages = repo.list(Package, filters={"archived": 0}, order_by="id", descending=True)
        counts = {}
        for sub in repo.list(Subscription):
            if sub.package_id is not None:
                counts[sub.package_id] = counts.get(sub.package_id, 0) + 1
        setting = repo.get(Setting, "allow_package_speed")
        try:
            maximum_speed = max(1, int(get_network().maximum_speed_mbps()))
        except Exception:
            maximum_speed = 100
        return jsonify(
            packages=[{**package.to_record(), "subscriptions": counts.get(package.id, 0)} for package in packages],
            offers=[offer.to_record() for offer in offers],
            allow_package_speed=bool(setting and setting.value == "1"),
            max_speed_mbps=maximum_speed,
        )
    db = connect()
    queries = {
        "packages": "SELECT p.*,(SELECT COUNT(*) FROM subscriptions s WHERE s.package_id=p.id) subscriptions FROM packages p WHERE archived=0 ORDER BY id DESC",
        "payments": "SELECT p.*,c.phone,s.package_name subscription_name FROM payments p JOIN customers c ON c.id=p.customer_id LEFT JOIN subscriptions s ON s.id=p.subscription_id ORDER BY p.id DESC LIMIT 500",
        "devices": "SELECT d.*,c.phone FROM devices d LEFT JOIN customers c ON c.id=d.customer_id ORDER BY d.id DESC",
        "subscriptions": "SELECT s.*,c.phone,(SELECT code FROM reconnection_codes r WHERE r.subscription_id=s.id AND r.status='active') code FROM subscriptions s JOIN customers c ON c.id=s.customer_id ORDER BY s.id DESC LIMIT 500",
        "expenses": "SELECT * FROM expenses ORDER BY expense_date DESC,id DESC",
    }
    if resource == "customers":
        rows = db.execute("SELECT c.*,(SELECT COUNT(*) FROM subscriptions s WHERE s.customer_id=c.id) subscriptions,(SELECT code FROM reconnection_codes r WHERE r.customer_id=c.id AND r.status='active' ORDER BY id DESC LIMIT 1) code FROM customers c ORDER BY c.id DESC LIMIT 500").fetchall()
        return jsonify([dict(row) for row in rows])
    if resource == "vouchers":
        rows = db.execute("SELECT r.id,r.code,r.status code_status,r.created_at,r.expires_at,r.last_used_at,s.id subscription_id,s.status subscription_status,s.package_name,s.price,c.phone FROM reconnection_codes r JOIN subscriptions s ON s.id=r.subscription_id JOIN customers c ON c.id=r.customer_id ORDER BY r.id DESC LIMIT 1000").fetchall()
        return jsonify([dict(row) for row in rows])
    if resource == "monitoring":
        rows = db.execute("SELECT n.id,n.router_session_id,n.ip,COALESCE(NULLIF(n.mac,''),d.mac,'') mac,n.started_at,n.ended_at,n.status,n.upload_bytes,n.download_bytes,c.phone,s.package_name FROM network_sessions n LEFT JOIN devices d ON d.id=n.device_id LEFT JOIN subscriptions s ON s.id=n.subscription_id LEFT JOIN customers c ON c.id=s.customer_id ORDER BY n.id DESC LIMIT 1000").fetchall()
        return jsonify([dict(row) for row in rows])
    if resource == "dashboard":
        today = subscription.now().date().isoformat()
        first_day = (subscription.now().date() - __import__("datetime").timedelta(days=6)).isoformat()
        stats = {"customers": db.execute("SELECT COUNT(*) FROM customers").fetchone()[0], "active": db.execute("SELECT COUNT(*) FROM subscriptions WHERE status='active' AND expires_at>?", (subscription.stamp(),)).fetchone()[0], "expired": db.execute("SELECT COUNT(*) FROM subscriptions WHERE status='expired'").fetchone()[0], "devices": db.execute("SELECT COUNT(*) FROM devices WHERE authorized=1").fetchone()[0], "today": db.execute("SELECT COALESCE(SUM(amount),0) FROM payments WHERE status='success' AND substr(created_at,1,10)=substr(?,1,10)", (subscription.stamp(),)).fetchone()[0], "revenue": db.execute("SELECT COALESCE(SUM(amount),0) FROM payments WHERE status='success'").fetchone()[0], "pending": db.execute("SELECT COUNT(*) FROM payments WHERE status='pending'").fetchone()[0]}
        recent = db.execute("SELECT p.*,c.phone FROM payments p JOIN customers c ON c.id=p.customer_id ORDER BY p.id DESC LIMIT 12").fetchall()
        daily = db.execute("WITH RECURSIVE days(day) AS (SELECT date(?) UNION ALL SELECT date(day,'+1 day') FROM days WHERE day<date(?)) SELECT days.day,COALESCE(SUM(CASE WHEN p.status='success' THEN p.amount ELSE 0 END),0) revenue,COUNT(DISTINCT CASE WHEN p.status='success' THEN p.customer_id END) customers,COUNT(CASE WHEN p.status='success' THEN p.id END) transactions FROM days LEFT JOIN payments p ON substr(p.created_at,1,10)=days.day GROUP BY days.day ORDER BY days.day", (first_day, today)).fetchall()
        heatmap = db.execute("SELECT CAST(strftime('%w',substr(created_at,1,10)) AS INTEGER) weekday,CAST(substr(created_at,12,2) AS INTEGER) hour,COALESCE(SUM(amount),0) revenue,COUNT(*) transactions FROM payments WHERE status='success' AND substr(created_at,1,10)>=? AND substr(created_at,1,10)<=? GROUP BY weekday,hour ORDER BY weekday,hour", (first_day, today)).fetchall()
        mix = db.execute("SELECT status,COUNT(*) total FROM subscriptions GROUP BY status ORDER BY total DESC").fetchall()
        return jsonify(stats=stats, recent=[dict(r) for r in recent], daily=[dict(r) for r in daily], revenue_heatmap=[dict(r) for r in heatmap], pass_mix=[dict(r) for r in mix])
    if resource == "settings":
        values = {row["key"]: row["value"] for row in db.execute("SELECT key,value FROM settings").fetchall()}
        admin = db.execute("SELECT username FROM admins WHERE id=?", (session["admin_id"],)).fetchone()
        package_secret = values.get("package_paystack_secret_key", "")
        package_public_key = values.get("package_paystack_public_key", "")
        package_webhook_secret = values.get("package_paystack_webhook_secret", "")
        router_password = values.get("router_password", "")
        values.pop("package_paystack_secret_key", None)
        values.pop("package_paystack_public_key", None)
        values.pop("package_paystack_webhook_secret", None)
        values.pop("router_password", None)
        try:
            maximum_speed = max(1, int(get_network().maximum_speed_mbps()))
        except Exception:
            maximum_speed = 100
        return jsonify(values=values, username=admin["username"] if admin else "", network_mode=current_app.config["NETWORK_MODE"], payment_mode=current_app.config["PAYMENT_MODE"], paystack_configured=bool(package_secret or current_app.config["PAYSTACK_SECRET_KEY"]), package_paystack_configured=bool(package_secret or current_app.config["PAYSTACK_SECRET_KEY"]), package_paystack_override=bool(package_secret), package_paystack_public_configured=bool(package_public_key or current_app.config["PAYSTACK_PUBLIC_KEY"]), package_paystack_public_override=bool(package_public_key), package_paystack_webhook_override=bool(package_webhook_secret), router_password_configured=bool(router_password), router_mode=values.get("router_mode", current_app.config["NETWORK_MODE"]), maximum_speed_mbps=maximum_speed)
    if resource == "subscriptions":
        rows = db.execute(queries[resource]).fetchall()
        customers = db.execute("SELECT id,phone FROM customers WHERE active=1 ORDER BY id DESC").fetchall()
        packages = db.execute("SELECT id,name,price FROM packages WHERE active=1 AND archived=0 ORDER BY name").fetchall()
        return jsonify(subscriptions=[dict(r) for r in rows], customers=[dict(r) for r in customers], packages=[dict(r) for r in packages])
    if resource == "reports/payments.csv":
        date_from, date_to, error = _report_date_range()
        if error:
            return jsonify(error=error), 400
        query = "SELECT COALESCE(NULLIF(p.mpesa_reference,''),p.reference),p.phone,p.package_name,p.amount,p.currency,p.provider,p.method,p.status,p.verified,p.created_at FROM payments p"
        params = ()
        if date_from:
            query += " WHERE date(p.created_at) BETWEEN ? AND ?"
            params = (date_from, date_to)
        rows = db.execute(query + " ORDER BY p.id DESC", params).fetchall()
        output = io.StringIO(); writer = csv.writer(output)
        writer.writerow(["Reference", "Customer", "Package", "Amount", "Currency", "Provider", "Method", "Status", "Verified", "Created"])
        writer.writerows([tuple(r) for r in rows])
        return Response(output.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=payment-report.csv"})
    if resource not in queries:
        abort(404)
    return jsonify([dict(row) for row in db.execute(queries[resource]).fetchall()])


@bp.route("/api/<resource>/<int:item_id>/<action>", methods=["POST"])
@api_admin_required
def api_action(resource, item_id, action):
    from flask import jsonify
    if resource == "offers":
        repo = get_repository()
        if action == "toggle":
            offer = repo.get(PrivateOffer, item_id)
            if offer:
                offer.active = 0 if offer.active else 1
                changed = repo.update(offer)
            else:
                changed = False
        elif action == "delete":
            changed = repo.delete(PrivateOffer, item_id)
        else:
            abort(404)
        if not changed:
            abort(404)
        repo.create(AuditLog(actor="admin", action=f"private_offer.{action}", detail=str(item_id), created_at=subscription.stamp()))
        repo.commit()
        return jsonify(ok=True)
    if resource == "packages" and action == "archive":
        repo = get_repository()
        package = repo.get(Package, item_id)
        if not package:
            abort(404)
        package.archived = 1
        package.active = 0
        repo.update(package)
        repo.commit()
        return jsonify(ok=True)
    db = connect()
    if resource == "expenses" and action == "delete":
        deleted = db.execute("DELETE FROM expenses WHERE id=?", (item_id,)).rowcount
        if not deleted:
            abort(404)
        db.execute("INSERT INTO audit_logs(actor,action,detail,created_at) VALUES('admin','expense.deleted',?,?)", (str(item_id), subscription.stamp()))
        db.commit()
        return jsonify(ok=True)
    if resource == "customers" and action == "toggle":
        db.execute("UPDATE customers SET active=1-active WHERE id=?", (item_id,))
        db.commit()
        return jsonify(ok=True)
    if resource == "subscriptions":
        row = db.execute("SELECT * FROM subscriptions WHERE id=?", (item_id,)).fetchone()
        if not row:
            abort(404)
        body = request.get_json(silent=True) or {}
        if action == "revoke":
            db.execute("UPDATE subscriptions SET status='revoked' WHERE id=?", (item_id,))
            db.execute("UPDATE reconnection_codes SET status='revoked' WHERE subscription_id=?", (item_id,))
            for device in db.execute("SELECT * FROM devices WHERE customer_id=? AND authorized=1", (row["customer_id"],)).fetchall():
                get_network().revoke(device["mac"])
                db.execute("UPDATE devices SET authorized=0 WHERE id=?", (device["id"],))
        elif action in ("extend", "manual"):
            if action == "manual" and not row["manual"]:
                return jsonify(error="Only manually activated subscriptions can be reactivated here"), 400
            if action == "extend":
                end = subscription.expiry(max(subscription.now(), __import__("datetime").datetime.fromisoformat(row["expires_at"])), int(body.get("value", 1)), body.get("unit", "days"))
                starts = row["starts_at"]
            else:
                starts = subscription.stamp()
                end = subscription.expiry(max(subscription.now(), __import__("datetime").datetime.fromisoformat(row["expires_at"])), row["duration_value"], row["duration_unit"])
            db.execute("UPDATE subscriptions SET status='active',starts_at=?,expires_at=? WHERE id=?", (starts, subscription.stamp(end), item_id))
            db.execute("UPDATE reconnection_codes SET status='active',expires_at=? WHERE subscription_id=?", (subscription.stamp(end), item_id))
        else:
            abort(404)
        db.execute("INSERT INTO audit_logs(actor,action,detail,created_at) VALUES('admin',?,?,?)", (f"subscription.{action}", str(item_id), subscription.stamp()))
        db.commit()
        return jsonify(ok=True)
    if resource == "devices":
        device = db.execute("SELECT * FROM devices WHERE id=?", (item_id,)).fetchone()
        if not device:
            abort(404)
        adapter = get_network()
        if action == "block":
            adapter.block(device["mac"]); db.execute("UPDATE devices SET blocked=1,authorized=0 WHERE id=?", (item_id,))
        elif action == "unblock":
            adapter.unblock(device["mac"]); db.execute("UPDATE devices SET blocked=0 WHERE id=?", (item_id,))
        elif action == "disconnect":
            adapter.disconnect(device["mac"]); db.execute("UPDATE devices SET authorized=0 WHERE id=?", (item_id,)); db.execute("UPDATE network_sessions SET status='disconnected',ended_at=? WHERE device_id=? AND status='active'", (subscription.stamp(), item_id))
        elif action == "remove":
            adapter.revoke(device["mac"]); db.execute("UPDATE network_sessions SET device_id=NULL WHERE device_id=?", (item_id,)); db.execute("DELETE FROM devices WHERE id=?", (item_id,))
        else:
            abort(404)
        db.commit()
        return jsonify(ok=True)
    abort(404)


@bp.post("/api/<resource>")
@api_admin_required
def api_save(resource):
    from flask import jsonify
    body = request.get_json(silent=True) or {}
    if resource in ("offers", "packages"):
        repo = get_repository()
        try:
            active = int(str(body.get("active", "1")).lower() in ("1", "true", "on"))
            if resource == "offers":
                name = str(body.get("name", "")).strip()[:120]
                description = str(body.get("description", "")).strip()[:500]
                speed = int(body.get("speed_mbps"))
                price = float(body.get("monthly_price"))
                if not name or speed <= 0 or not math.isfinite(price) or price <= 0:
                    raise ValueError()
                model = PrivateOffer(name=name, speed_mbps=speed, monthly_price=price, description=description, active=active, created_at=subscription.stamp())
                message = "private_offer.saved"
            else:
                name = str(body.get("name", "")).strip()
                description = str(body.get("description", "")).strip()
                price = float(body.get("price"))
                duration_value = int(body.get("duration_value"))
                duration_unit = str(body.get("duration_unit", ""))
                max_devices = int(body.get("max_devices"))
                speed_setting = repo.get(Setting, "allow_package_speed")
                include_speed = bool(speed_setting and speed_setting.value == "1") and str(body.get("include_speed_limit", "")).lower() in ("1", "true", "on")
                speed = int(body["speed_mbps"]) if include_speed else None
                try:
                    maximum_speed = max(1, int(get_network().maximum_speed_mbps()))
                except Exception:
                    maximum_speed = 100
                if not name or not math.isfinite(price) or price <= 0 or duration_value <= 0 or duration_unit not in ("minutes", "hours", "days", "weeks", "months") or max_devices <= 0:
                    raise ValueError()
                if speed is not None and not 1 <= speed <= maximum_speed:
                    raise ValueError()
                model = Package(name=name, description=description, price=price, duration_value=duration_value, duration_unit=duration_unit, max_devices=max_devices, speed_mbps=speed, active=active, created_at=subscription.stamp())
                message = "package.saved"
            item_id = body.get("id")
            if item_id:
                model.id = int(item_id)
                existing = repo.get(type(model), model.id)
                if not existing or (isinstance(model, Package) and existing.archived):
                    return jsonify(error="Offer or package not found"), 404
                model.created_at = existing.created_at
                if not repo.update(model):
                    return jsonify(error="Offer or package not found"), 404
            else:
                repo.create(model)
            repo.create(AuditLog(actor="admin", action=message, detail=name, created_at=subscription.stamp()))
            repo.commit()
            return jsonify(ok=True)
        except (ValueError, TypeError, KeyError):
            repo.rollback()
            message = "Enter a name, positive speed, and monthly price" if resource == "offers" else "Enter valid package details and a speed within the available network limit"
            return jsonify(error=message), 400

    db = connect()
    if resource == "expenses":
        expense_date = str(body.get("expense_date", "")).strip()
        category = str(body.get("category", "")).strip()[:80]
        notes = str(body.get("notes", "")).strip()[:500]
        try:
            datetime.strptime(expense_date, "%Y-%m-%d")
            amount = float(body.get("amount"))
            if not category or not math.isfinite(amount) or amount <= 0:
                raise ValueError()
        except (ValueError, TypeError):
            return jsonify(error="Enter a valid date, category, and positive amount"), 400
        db.execute("INSERT INTO expenses(expense_date,category,amount,notes,created_at) VALUES(?,?,?,?,?)", (expense_date, category, amount, notes, subscription.stamp()))
        db.execute("INSERT INTO audit_logs(actor,action,detail,created_at) VALUES('admin','expense.created',?,?)", (f"{category}: {amount:.2f} KES · {expense_date}", subscription.stamp()))
    elif resource == "subscriptions" and body.get("action") == "manual":
        try:
            customer = db.execute("SELECT * FROM customers WHERE id=? AND active=1", (int(body["customer_id"]),)).fetchone()
            pkg = db.execute("SELECT * FROM packages WHERE id=? AND active=1 AND archived=0", (int(body["package_id"]),)).fetchone()
            if not customer or not pkg: raise ValueError()
            now = subscription.now(); end = subscription.expiry(now, pkg["duration_value"], pkg["duration_unit"])
            speed_setting = db.execute("SELECT value FROM settings WHERE key='allow_package_speed'").fetchone()
            speed = pkg["speed_mbps"] if speed_setting and speed_setting["value"] == "1" else None
            sid = db.execute("INSERT INTO subscriptions(customer_id,package_id,status,package_name,price,duration_value,duration_unit,max_devices,speed_mbps,starts_at,expires_at,created_at,manual) VALUES(?,?,'active',?,?,?,?,?,?,?,?,?,1)", (customer["id"],pkg["id"],pkg["name"],pkg["price"],pkg["duration_value"],pkg["duration_unit"],pkg["max_devices"],speed,subscription.stamp(now),subscription.stamp(end),subscription.stamp(now))).lastrowid
            db.execute("INSERT INTO reconnection_codes(customer_id,subscription_id,code,created_at,expires_at) VALUES(?,?,?,?,?)", (customer["id"],sid,subscription.new_code(db),subscription.stamp(),subscription.stamp(end)))
            db.execute("INSERT INTO audit_logs(actor,action,detail,created_at) VALUES('admin','subscription.manual',?,?)", (str(sid),subscription.stamp()))
        except (ValueError, KeyError, TypeError):
            db.rollback(); return jsonify(error="Choose an active customer and package"), 400
    elif resource == "settings":
        for key in ("business_name", "wifi_name", "support_phone", "support_email"):
            if key in body:
                value = str(body.get(key, "")).strip()[:160]
                db.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
        if "auto_resolve" in body:
            db.execute("INSERT INTO settings(key,value) VALUES('auto_resolve',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", ("1" if str(body.get("auto_resolve", "0")) == "1" else "0",))
        for key in ("allow_package_speed", "auto_apply_network_settings", "family_safety_enabled"):
            if key in body:
                value = "1" if str(body.get(key, "0")) == "1" else "0"
                db.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
        for key in ("dns_primary", "dns_secondary", "family_dns_primary", "family_dns_secondary"):
            if key in body:
                value = str(body.get(key, "")).strip()[:64]
                if value:
                    import ipaddress
                    try:
                        ipaddress.ip_address(value)
                    except ValueError:
                        return jsonify(error=f"{key.replace('_', ' ').capitalize()} must be a valid IP address"), 400
                db.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
        secret = str(body.get("package_paystack_secret_key", "")).strip()
        if secret:
            db.execute("INSERT INTO settings(key,value) VALUES('package_paystack_secret_key',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (secret[:240],))
        public_key = str(body.get("package_paystack_public_key", "")).strip()
        if public_key:
            db.execute("INSERT INTO settings(key,value) VALUES('package_paystack_public_key',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (public_key[:240],))
        package_webhook_secret = str(body.get("package_paystack_webhook_secret", "")).strip()
        if package_webhook_secret:
            db.execute("INSERT INTO settings(key,value) VALUES('package_paystack_webhook_secret',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (package_webhook_secret[:240],))
        for key in ("router_mode", "router_host", "router_port", "router_username", "router_api_ssl"):
            if key in body:
                value = str(body.get(key, "")).strip()[:160]
                if key == "router_mode" and value not in ("", "mikrotik"):
                    return jsonify(error="Choose a supported router type"), 400
                if key == "router_host" and value and ("/" in value or "://" in value or any(char.isspace() for char in value)):
                    return jsonify(error="Enter the router host name or IP address only"), 400
                if key == "router_port":
                    try:
                        port = int(value)
                        if not 1 <= port <= 65535:
                            raise ValueError()
                        value = str(port)
                    except ValueError:
                        return jsonify(error="Router REST API port must be between 1 and 65535"), 400
                if key == "router_api_ssl":
                    value = "1" if value == "1" else "0"
                db.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
        router_password = str(body.get("router_password", "")).strip()
        if router_password:
            from services.credentials import encrypt_router_secret
            try:
                encrypted_password = encrypt_router_secret(router_password[:240])
            except RuntimeError as exc:
                return jsonify(error=str(exc)), 400
            db.execute("INSERT INTO settings(key,value) VALUES('router_password',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (encrypted_password,))
        db.execute("INSERT INTO audit_logs(actor,action,detail,created_at) VALUES('admin','settings.updated','Business, support, and payment recovery settings',?)", (subscription.stamp(),))
    elif resource == "maintenance":
        operation = body.get("operation")
        table = body.get("table")
        expected_confirmation = "RESET ALL DATA" if operation == "reset_all" else f"CLEAR {table}"
        if operation not in ("clear_table", "reset_all") or (operation == "clear_table" and table not in MAINTENANCE_TABLES):
            return jsonify(error="Choose a supported table or reset operation"), 400
        if body.get("confirmation") != expected_confirmation:
            return jsonify(error="The confirmation text did not match"), 400
        try:
            if operation == "reset_all":
                for name in RESET_TABLE_ORDER:
                    db.execute(f'DELETE FROM "{name}"')
                # Preserve the signed-in administrator to avoid locking the owner out.
                db.execute("DELETE FROM admins WHERE id<>?", (session["admin_id"],))
                detail = "All business data cleared; current admin login preserved"
            elif table == "admins":
                deleted = db.execute("DELETE FROM admins WHERE id<>?", (session["admin_id"],)).rowcount
                detail = f"Cleared {deleted} other administrator account(s); current login preserved"
            else:
                deleted = db.execute(f'DELETE FROM "{table}"').rowcount
                detail = f"Cleared {deleted} row(s) from {table}"
            db.execute("INSERT INTO audit_logs(actor,action,detail,created_at) VALUES(?,?,?,?)", ("admin", "maintenance." + operation, detail, subscription.stamp()))
            db.commit()
            return jsonify(ok=True, message=detail)
        except sqlite3.IntegrityError:
            db.rollback()
            return jsonify(error="This table still has dependent records. Clear its dependent tables first, then retry."), 409
        except Exception:
            db.rollback()
            current_app.logger.exception("Admin database maintenance failed")
            return jsonify(error="The requested cleanup could not be completed"), 500
    elif resource == "credentials":
        row = db.execute("SELECT * FROM admins WHERE id=? AND active=1", (session["admin_id"],)).fetchone()
        username, current = str(body.get("username", "")).strip(), body.get("current_password", "")
        new, confirm = body.get("new_password", ""), body.get("confirm_password", "")
        if not row or not check_password_hash(row["password_hash"], current): return jsonify(error="Current password is incorrect"), 400
        if not username or len(username)>80: return jsonify(error="Enter a username up to 80 characters"), 400
        if new and (len(new)<10 or new!=confirm): return jsonify(error="New passwords must match and be at least 10 characters"), 400
        try:
            if new: db.execute("UPDATE admins SET username=?,password_hash=? WHERE id=?", (username,generate_password_hash(new),row["id"]))
            else: db.execute("UPDATE admins SET username=? WHERE id=?", (username,row["id"]))
        except Exception:
            db.rollback(); return jsonify(error="That username is already in use"), 400
        db.execute("INSERT INTO audit_logs(actor,action,detail,created_at) VALUES(?,?,?,?)", (username,"admin.credentials.updated","Admin login updated",subscription.stamp()))
    else:
        abort(404)
    db.commit()
    return jsonify(ok=True)


@bp.get("/")
@login_required
def dashboard():
    db = connect()
    stats = {
        "customers": db.execute("SELECT COUNT(*) FROM customers").fetchone()[0],
        "active": db.execute("SELECT COUNT(*) FROM subscriptions WHERE status='active' AND expires_at>?", (subscription.stamp(),)).fetchone()[0],
        "expired": db.execute("SELECT COUNT(*) FROM subscriptions WHERE status='expired'").fetchone()[0],
        "devices": db.execute("SELECT COUNT(*) FROM devices WHERE authorized=1").fetchone()[0],
        "today": db.execute("SELECT COALESCE(SUM(amount),0) FROM payments WHERE status='success' AND substr(created_at,1,10)=substr(?,1,10)", (subscription.stamp(),)).fetchone()[0],
        "revenue": db.execute("SELECT COALESCE(SUM(amount),0) FROM payments WHERE status='success'").fetchone()[0],
        "pending": db.execute("SELECT COUNT(*) FROM payments WHERE status='pending'").fetchone()[0],
    }
    recent = db.execute("SELECT p.*,c.phone FROM payments p JOIN customers c ON c.id=p.customer_id ORDER BY p.id DESC LIMIT 12").fetchall()
    daily = db.execute("SELECT substr(created_at,1,10) day,COALESCE(SUM(amount),0) revenue,COUNT(*) transactions FROM payments WHERE status='success' AND created_at>=date(?, '-6 days') GROUP BY day ORDER BY day", (subscription.stamp(),)).fetchall()
    pass_mix = db.execute("SELECT status,COUNT(*) total FROM subscriptions GROUP BY status ORDER BY total DESC").fetchall()
    return render_template("admin/dashboard.html", stats=stats, recent=recent,
                           daily=[dict(r) for r in daily], pass_mix=[dict(r) for r in pass_mix])


@bp.get("/reports/payments.csv")
@login_required
def payment_report():
    date_from, date_to, error = _report_date_range()
    if error:
        abort(400, description=error)
    query = "SELECT COALESCE(NULLIF(p.mpesa_reference,''),p.reference),p.phone,p.package_name,p.amount,p.currency,p.provider,p.method,p.status,p.verified,p.created_at FROM payments p"
    params = ()
    if date_from:
        query += " WHERE date(p.created_at) BETWEEN ? AND ?"
        params = (date_from, date_to)
    rows = connect().execute(query + " ORDER BY p.id DESC", params).fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Reference", "Customer", "Package", "Amount", "Currency", "Provider", "Method", "Status", "Verified", "Created"])
    writer.writerows([tuple(r) for r in rows])
    return Response(output.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=payment-report.csv"})


@bp.route("/packages", methods=["GET", "POST"])
@login_required
def packages():
    db = connect()
    if request.method == "POST":
        try:
            name = request.form["name"].strip()
            description = request.form.get("description", "").strip()
            price = float(request.form["price"])
            duration = int(request.form["duration_value"])
            unit = request.form["duration_unit"]
            devices = int(request.form["max_devices"])
            if not name or price <= 0 or duration <= 0 or devices <= 0 or unit not in ("minutes", "hours", "days", "weeks", "months"):
                raise ValueError("Check each package value")
            pid = request.form.get("id")
            values = (name, description, price, duration, unit, devices, int(request.form.get("active") == "1"))
            if pid:
                db.execute("UPDATE packages SET name=?,description=?,price=?,duration_value=?,duration_unit=?,max_devices=?,active=? WHERE id=? AND archived=0", values + (int(pid),))
            else:
                db.execute("INSERT INTO packages(name,description,price,duration_value,duration_unit,max_devices,active,created_at) VALUES(?,?,?,?,?,?,?,?)", values + (subscription.stamp(),))
            db.execute("INSERT INTO audit_logs(actor,action,detail,created_at) VALUES('admin','package.saved',?,?)", (name, subscription.stamp()))
            db.commit()
            flash("Package saved", "success")
        except (ValueError, KeyError):
            db.rollback()
            flash("Enter a valid name, price, duration, unit, and device limit", "error")
        return redirect(url_for("admin.packages"))
    rows = db.execute("SELECT p.*,(SELECT COUNT(*) FROM subscriptions s WHERE s.package_id=p.id) subscriptions FROM packages p WHERE archived=0 ORDER BY id DESC").fetchall()
    return render_template("admin/packages.html", packages=rows)


@bp.post("/packages/<int:pid>/archive")
@login_required
def archive_package(pid):
    db = connect()
    db.execute("UPDATE packages SET archived=1,active=0 WHERE id=?", (pid,))
    db.commit()
    flash("Package archived", "success")
    return redirect(url_for("admin.packages"))


@bp.get("/payments")
@login_required
def payments():
    rows = connect().execute("SELECT p.*,c.phone,s.package_name FROM payments p JOIN customers c ON c.id=p.customer_id LEFT JOIN subscriptions s ON s.id=p.subscription_id ORDER BY p.id DESC LIMIT 500").fetchall()
    return render_template("admin/payments.html", payments=rows)


@bp.get("/customers")
@login_required
def customers():
    rows = connect().execute("SELECT c.*,(SELECT COUNT(*) FROM subscriptions s WHERE s.customer_id=c.id) subscriptions,(SELECT code FROM reconnection_codes r WHERE r.customer_id=c.id AND r.status='active' ORDER BY id DESC LIMIT 1) code FROM customers c ORDER BY c.id DESC LIMIT 500").fetchall()
    return render_template("admin/customers.html", customers=rows)


@bp.post("/customers/<int:cid>/toggle")
@login_required
def toggle_customer(cid):
    db = connect()
    db.execute("UPDATE customers SET active=1-active WHERE id=?", (cid,))
    db.commit()
    return redirect(url_for("admin.customers"))


@bp.get("/devices")
@login_required
def devices():
    rows = connect().execute("SELECT d.*,c.phone FROM devices d LEFT JOIN customers c ON c.id=d.customer_id ORDER BY d.id DESC").fetchall()
    return render_template("admin/devices.html", devices=rows)


@bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    db = connect()
    if request.method == "POST":
        for key in ("business_name", "wifi_name", "support_phone", "support_email"):
            value = request.form.get(key, "").strip()[:160]
            db.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
        db.execute("INSERT INTO audit_logs(actor,action,detail,created_at) VALUES('admin','settings.updated','Business and support settings',?)", (subscription.stamp(),))
        db.commit()
        flash("Settings saved", "success")
        return redirect(url_for("admin.settings"))
    values = {row["key"]: row["value"] for row in db.execute("SELECT key,value FROM settings").fetchall()}
    admin = db.execute("SELECT username FROM admins WHERE id=?", (session["admin_id"],)).fetchone()
    return render_template("admin/settings.html", values=values, admin_username=admin["username"] if admin else "",
                           network_mode=current_app.config["NETWORK_MODE"], payment_mode=current_app.config["PAYMENT_MODE"], paystack_configured=bool(current_app.config["PAYSTACK_SECRET_KEY"]))


@bp.post("/settings/admin-credentials")
@login_required
def update_admin_credentials():
    db = connect()
    row = db.execute("SELECT * FROM admins WHERE id=? AND active=1", (session["admin_id"],)).fetchone()
    current_password = request.form.get("current_password", "")
    username = request.form.get("username", "").strip()
    new_password = request.form.get("new_password", "")
    confirm = request.form.get("confirm_password", "")
    if not row or not check_password_hash(row["password_hash"], current_password):
        flash("Current password is incorrect", "error")
    elif not username or len(username) > 80:
        flash("Enter a username up to 80 characters", "error")
    elif new_password and (len(new_password) < 10 or new_password != confirm):
        flash("New passwords must match and be at least 10 characters", "error")
    else:
        try:
            if new_password:
                db.execute("UPDATE admins SET username=?,password_hash=? WHERE id=?", (username, generate_password_hash(new_password), row["id"]))
            else:
                db.execute("UPDATE admins SET username=? WHERE id=?", (username, row["id"]))
            db.execute("INSERT INTO audit_logs(actor,action,detail,created_at) VALUES(?,?,?,?)", (username, "admin.credentials.updated", "Admin login updated", subscription.stamp()))
            db.commit()
            flash("Admin login updated", "success")
        except Exception:
            db.rollback()
            flash("That username is already in use", "error")
    return redirect(url_for("admin.settings"))


@bp.get("/subscriptions")
@login_required
def subscriptions():
    db = connect()
    rows = db.execute("SELECT s.*,c.phone,(SELECT code FROM reconnection_codes r WHERE r.subscription_id=s.id AND r.status='active') code FROM subscriptions s JOIN customers c ON c.id=s.customer_id ORDER BY s.id DESC LIMIT 500").fetchall()
    customers = db.execute("SELECT id,phone FROM customers WHERE active=1 ORDER BY id DESC").fetchall()
    packages = db.execute("SELECT id,name,price FROM packages WHERE active=1 AND archived=0 ORDER BY name").fetchall()
    return render_template("admin/subscriptions.html", subscriptions=rows, customers=customers, packages=packages)


@bp.post("/subscriptions/<int:sid>/<action>")
@login_required
def subscription_action(sid, action):
    db = connect()
    row = db.execute("SELECT * FROM subscriptions WHERE id=?", (sid,)).fetchone()
    if not row:
        abort(404)
    if action == "revoke":
        db.execute("UPDATE subscriptions SET status='revoked' WHERE id=?", (sid,))
        db.execute("UPDATE reconnection_codes SET status='revoked' WHERE subscription_id=?", (sid,))
        for device in db.execute("SELECT * FROM devices WHERE customer_id=? AND authorized=1", (row["customer_id"],)).fetchall():
            try:
                get_network().revoke(device["mac"])
                db.execute("UPDATE devices SET authorized=0 WHERE id=?", (device["id"],))
            except Exception as exc:
                db.rollback()
                flash(f"Subscription revoke saved incompletely; router operation failed: {exc}", "error")
                return redirect(url_for("admin.subscriptions"))
    elif action == "extend":
        # Extending from the later of now/current expiry prevents shortening an active pass.
        current = subscription.now()
        try:
            expiry = subscription.expiry(max(current, __import__("datetime").datetime.fromisoformat(row["expires_at"])), int(request.form.get("value", "1")), request.form.get("unit", "days"))
        except (ValueError, KeyError):
            flash("Invalid extension duration", "error")
            return redirect(url_for("admin.subscriptions"))
        db.execute("UPDATE subscriptions SET expires_at=?,status='active' WHERE id=?", (subscription.stamp(expiry), sid))
        db.execute("UPDATE reconnection_codes SET status='active',expires_at=? WHERE subscription_id=?", (subscription.stamp(expiry), sid))
    elif action == "manual":
        if not row["manual"]:
            flash("Only manually activated subscriptions can be reactivated here", "error")
            return redirect(url_for("admin.subscriptions"))
        expiry = max(subscription.now(), __import__("datetime").datetime.fromisoformat(row["expires_at"]))
        expiry = subscription.expiry(expiry, row["duration_value"], row["duration_unit"])
        db.execute("UPDATE subscriptions SET status='active',starts_at=?,expires_at=? WHERE id=?", (subscription.stamp(), subscription.stamp(expiry), sid))
        db.execute("UPDATE reconnection_codes SET status='active',expires_at=? WHERE subscription_id=?", (subscription.stamp(expiry), sid))
    else:
        abort(404)
    db.execute("INSERT INTO audit_logs(actor,action,detail,created_at) VALUES('admin',?,?,?)", (f"subscription.{action}", str(sid), subscription.stamp()))
    db.commit()
    return redirect(url_for("admin.subscriptions"))


@bp.post("/subscriptions/manual")
@login_required
def manual_subscription():
    db = connect()
    try:
        cid, pid = int(request.form["customer_id"]), int(request.form["package_id"])
        customer = db.execute("SELECT * FROM customers WHERE id=? AND active=1", (cid,)).fetchone()
        pkg = db.execute("SELECT * FROM packages WHERE id=? AND active=1 AND archived=0", (pid,)).fetchone()
        if not customer or not pkg:
            raise ValueError("Customer or package unavailable")
        now = subscription.now()
        end = subscription.expiry(now, pkg["duration_value"], pkg["duration_unit"])
        speed_setting = db.execute("SELECT value FROM settings WHERE key='allow_package_speed'").fetchone()
        speed = pkg["speed_mbps"] if speed_setting and speed_setting["value"] == "1" else None
        sid = db.execute("INSERT INTO subscriptions(customer_id,package_id,status,package_name,price,duration_value,duration_unit,max_devices,speed_mbps,starts_at,expires_at,created_at,manual) VALUES(?,?,'active',?,?,?,?,?,?,?,?,?,1)", (cid,pid,pkg["name"],pkg["price"],pkg["duration_value"],pkg["duration_unit"],pkg["max_devices"],speed,subscription.stamp(now),subscription.stamp(end),subscription.stamp(now))).lastrowid
        db.execute("INSERT INTO reconnection_codes(customer_id,subscription_id,code,created_at,expires_at) VALUES(?,?,?,?,?)", (cid,sid,subscription.new_code(db),subscription.stamp(),subscription.stamp(end)))
        db.execute("INSERT INTO audit_logs(actor,action,detail,created_at) VALUES('admin','subscription.manual',?,?)", (str(sid),subscription.stamp()))
        db.commit()
    except (ValueError, KeyError):
        db.rollback()
        flash("Manual activation failed: choose an active customer and package", "error")
    return redirect(url_for("admin.subscriptions"))


@bp.post("/devices/<int:did>/<action>")
@login_required
def device_action(did, action):
    db = connect()
    device = db.execute("SELECT * FROM devices WHERE id=?", (did,)).fetchone()
    if not device:
        abort(404)
    try:
        adapter = get_network()
        if action == "block":
            adapter.block(device["mac"])
            db.execute("UPDATE devices SET blocked=1,authorized=0 WHERE id=?", (did,))
        elif action == "unblock":
            adapter.unblock(device["mac"])
            db.execute("UPDATE devices SET blocked=0 WHERE id=?", (did,))
        elif action == "remove":
            adapter.revoke(device["mac"])
            db.execute("UPDATE network_sessions SET device_id=NULL WHERE device_id=?", (did,))
            db.execute("DELETE FROM devices WHERE id=?", (did,))
        elif action == "disconnect":
            adapter.disconnect(device["mac"])
            db.execute("UPDATE devices SET authorized=0 WHERE id=?", (did,))
            db.execute("UPDATE network_sessions SET status='disconnected',ended_at=? WHERE device_id=? AND status='active'", (subscription.stamp(), did))
        else:
            abort(404)
        db.commit()
    except Exception as exc:
        db.rollback()
        flash(f"Network operation failed: {exc}", "error")
    return redirect(url_for("admin.devices"))
