import hashlib
import hmac
import re
import pytest

from config import Config
from database import connect
from app import create_app
from services import subscription
from services import payment
from services import system_subscription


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


def test_paystack_success_validation_rejects_reference_amount_and_currency_mismatch():
    valid = {"reference": "AB12CD34EF", "status": "success", "amount": 7000, "currency": "KES"}
    payment.validate_successful_transaction(valid, "AB12CD34EF", 70)

    for update in (
        {"reference": "OTHERREF12"},
        {"amount": "NaN"},
        {"amount": 7001},
        {"currency": "USD"},
    ):
        transaction = {**valid, **update}
        with pytest.raises(payment.PaystackError):
            payment.validate_successful_transaction(transaction, "AB12CD34EF", 70)


def test_signed_invalid_webhook_json_shape_is_rejected(tmp_path, monkeypatch):
    app = configured_app(tmp_path, monkeypatch)
    client = app.test_client()
    body = b'[]'
    signature = hmac.new(b"whsec_fake", body, hashlib.sha512).hexdigest()
    response = client.post("/webhooks/paystack", data=body, headers={"Paystack-Signature": signature})
    assert response.status_code == 400


def test_system_payment_rejects_mismatched_paystack_reference(tmp_path, monkeypatch):
    app = configured_app(tmp_path, monkeypatch)
    reference = "SYS123456789"
    monkeypatch.setattr(system_subscription, "refresh_system_subscription_config", lambda config: config.update(SYSTEM_SUBSCRIPTION_PAYSTACK_SECRET_KEY="sk_system_test"))
    monkeypatch.setattr(payment, "verify", lambda value, **kwargs: {"reference": "OTHER123456", "status": "success", "amount": 100000, "currency": "KES"})

    with app.app_context():
        db = connect()
        now = subscription.stamp()
        db.execute("INSERT INTO system_subscription_payments(reference,phone,amount,status,created_at,updated_at) VALUES(?,?,?,'pending',?,?)", (reference, "+254712345678", 1000, now, now))
        db.commit()
        status, _ = system_subscription.verify_payment(db, reference)
        assert status == "failed"
        assert db.execute("SELECT status FROM system_subscription_payments WHERE reference=?", (reference,)).fetchone()["status"] == "pending"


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


def test_webhook_retries_after_transient_unverified_response(tmp_path, monkeypatch):
    import routes.customer as customer

    app = configured_app(tmp_path, monkeypatch)
    package_id = add_package(app)
    monkeypatch.setattr(customer.payment, "charge", lambda *args, **kwargs: {"status": "pay_offline"})
    client = app.test_client()
    started = client.post("/api/payments", json={"package_id": package_id, "phone": "0712345678"})
    reference = started.json["reference"]
    body = (f'{{"id":"retry-{reference}","event":"charge.success","data":{{"reference":"{reference}"}}}}').encode()
    headers = {"Content-Type": "application/json", "Paystack-Signature": hmac.new(b"whsec_fake", body, hashlib.sha512).hexdigest()}

    monkeypatch.setattr(customer.payment, "verify", lambda value: {"reference": value, "status": "pending", "amount": 7000, "currency": "KES"})
    assert client.post("/webhooks/paystack", data=body, headers=headers).status_code == 503
    with app.app_context():
        assert connect().execute("SELECT COUNT(*) FROM webhook_events WHERE event_key=?", ("internet:retry-" + reference,)).fetchone()[0] == 0

    monkeypatch.setattr(customer.payment, "verify", lambda value: {"reference": value, "status": "success", "amount": 7000, "currency": "KES"})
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
