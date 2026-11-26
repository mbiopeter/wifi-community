import hashlib
import hmac
import re

from config import Config
from database import connect
from app import create_app
from services import subscription


def configured_app(tmp_path, monkeypatch):
    monkeypatch.setattr(Config, "DATABASE", tmp_path / "wifi-test.sqlite")
    monkeypatch.setattr(Config, "ADMIN_PASSWORD", "test-admin-password")
    monkeypatch.setattr(Config, "PAYSTACK_SECRET_KEY", "sk_test_fake")
    monkeypatch.setattr(Config, "PAYSTACK_WEBHOOK_SECRET", "whsec_fake")
    app = create_app()
    app.config.update(TESTING=True, SECRET_KEY="test-secret-key-with-sufficient-length", SYSTEM_FREE_DAYS=36500)
    with app.app_context():
        connect().execute("UPDATE system_subscription SET paid_until='2099-01-01T00:00:00+00:00' WHERE id=1")
        connect().commit()
    return app


def add_package(app, price=70, duration=1):
    with app.app_context():
        db = connect()
        cur = db.execute("INSERT INTO packages(name,description,price,duration_value,duration_unit,max_devices,active,created_at) VALUES('Day Pass','Test',?,?, 'days',2,1,?)", (price, duration, subscription.stamp()))
        db.commit()
        return cur.lastrowid


def test_payment_verification_activates_one_snapshot_subscription(tmp_path, monkeypatch):
    import routes.customer as customer

    app = configured_app(tmp_path, monkeypatch)
    package_id = add_package(app)
    monkeypatch.setattr(customer.payment, "charge", lambda *args, **kwargs: {"status": "pay_offline", "display_text": "Approve on phone"})
    client = app.test_client()
    initiated = client.post("/api/payments", json={"package_id": package_id, "phone": "0712345678"})
    assert initiated.status_code == 202
    reference = initiated.json["reference"]
    with app.app_context():
        db = connect()
        db.execute("UPDATE packages SET price=90,duration_value=4,max_devices=5 WHERE id=?", (package_id,))
        db.commit()
    monkeypatch.setattr(customer.payment, "verify", lambda ref: {"reference": ref, "status": "success", "amount": 7000, "currency": "KES"})
    result = client.get(f"/api/payments/{reference}")
    assert result.json["status"] == "success"
    assert re.fullmatch(r"\d{8}", result.json["code"])
    assert result.json["max_devices"] == 2
    again = client.get(f"/api/payments/{reference}")
    assert again.json["code"] == result.json["code"]
    with app.app_context():
        db = connect()
        assert db.execute("SELECT COUNT(*) FROM subscriptions").fetchone()[0] == 1
        assert db.execute("SELECT COUNT(*) FROM reconnection_codes").fetchone()[0] == 1
        sub = db.execute("SELECT * FROM subscriptions").fetchone()
        assert sub["price"] == 70 and sub["duration_value"] == 1 and sub["max_devices"] == 2


def test_unverified_payment_and_bad_signature_do_not_activate(tmp_path, monkeypatch):
    import routes.customer as customer

    app = configured_app(tmp_path, monkeypatch)
    package_id = add_package(app)
    monkeypatch.setattr(customer.payment, "charge", lambda *args, **kwargs: {"status": "pay_offline"})
    client = app.test_client()
    started = client.post("/api/payments", json={"package_id": package_id, "phone": "254712345678"})
    ref = started.json["reference"]
    monkeypatch.setattr(customer.payment, "verify", lambda _: {"reference": ref, "status": "pending", "amount": 7000, "currency": "KES"})
    assert client.get(f"/api/payments/{ref}").json["status"] == "pending"
    bad = client.post("/webhooks/paystack", data=b'{"event":"charge.success"}', headers={"Paystack-Signature": "wrong"})
    assert bad.status_code == 401
    with app.app_context():
        assert connect().execute("SELECT COUNT(*) FROM subscriptions").fetchone()[0] == 0


def test_valid_webhook_verifies_and_is_idempotent(tmp_path, monkeypatch):
    import routes.customer as customer

    app = configured_app(tmp_path, monkeypatch)
    package_id = add_package(app)
    monkeypatch.setattr(customer.payment, "charge", lambda *args, **kwargs: {"status": "pay_offline"})
    client = app.test_client()
    started = client.post("/api/payments", json={"package_id": package_id, "phone": "0112345678"})
    ref = started.json["reference"]
    monkeypatch.setattr(customer.payment, "verify", lambda value: {"reference": value, "status": "success", "amount": 7000, "currency": "KES"})
    body = (f'{{"id":"event-{ref}","event":"charge.success","data":{{"reference":"{ref}"}}}}').encode()
    signature = hmac.new(b"whsec_fake", body, hashlib.sha512).hexdigest()
    headers = {"Content-Type": "application/json", "Paystack-Signature": signature}
    assert client.post("/webhooks/paystack", data=body, headers=headers).status_code == 200
    assert client.post("/webhooks/paystack", data=body, headers=headers).status_code == 200
    with app.app_context():
        assert connect().execute("SELECT COUNT(*) FROM subscriptions").fetchone()[0] == 1


def test_admin_login_and_dashboard_package_creation(tmp_path, monkeypatch):
    app = configured_app(tmp_path, monkeypatch)
    client = app.test_client()
    login_page = client.get("/admin/login")
    token = re.search(r'name="csrf" value="([^"]+)"', login_page.get_data(as_text=True)).group(1)
    signed_in = client.post("/admin/login", data={"username": "admin", "password": "test-admin-password", "csrf": token})
    assert signed_in.status_code == 302
    for path in ("/admin/", "/admin/packages", "/admin/subscriptions", "/admin/payments", "/admin/customers", "/admin/devices", "/admin/settings"):
        assert client.get(path).status_code == 200
    token = re.search(r'name="csrf" value="([^"]+)"', client.get("/admin/packages").get_data(as_text=True)).group(1)
    saved = client.post("/admin/packages", data={"csrf": token, "name": "Hourly", "price": "25", "duration_value": "3", "duration_unit": "hours", "max_devices": "2", "description": "Short pass", "active": "1"})
    assert saved.status_code == 302
    with app.app_context():
        package = connect().execute("SELECT * FROM packages WHERE name='Hourly'").fetchone()
        assert package["price"] == 25 and package["duration_value"] == 3 and package["max_devices"] == 2
