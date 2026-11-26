import sqlite3
import pytest

from flask import Flask

from config import Config
from database import SCHEMA, connect, init_db, transaction
from models import Package, PrivateOffer, Setting, Tenant
from repositories import SQLiteRepository, TenantScopedRepository
from routes.admin import bp as admin_bp
from database import init_db


def repository():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.executescript(SCHEMA)
    return SQLiteRepository(connection)


def test_models_round_trip_existing_package_table_without_schema_changes():
    repo = repository()
    package = repo.create(Package(
        name="Daily", description="Public access", price=100,
        duration_value=1, duration_unit="days", max_devices=2,
        created_at="2026-01-01T00:00:00+03:00",
    ))

    loaded = repo.get(Package, package.id)
    assert loaded == package
    assert repo.list(Package, filters={"archived": 0}) == [package]

    loaded.price = 120
    assert repo.update(loaded)
    assert repo.get(Package, package.id).price == 120


def test_private_offer_and_package_records_are_independent():
    repo = repository()
    repo.create(Package(name="Public", price=50, max_devices=1, created_at="now"))
    offer = repo.create(PrivateOffer(
        name="Home 20 Mbps", speed_mbps=20, monthly_price=2500,
        description="Private monthly service", created_at="now",
    ))

    assert repo.list(Package)[0].name == "Public"
    assert repo.list(PrivateOffer)[0] == offer
    assert repo.delete(PrivateOffer, offer.id)
    assert repo.list(PrivateOffer) == []
    assert repo.list(Package)[0].name == "Public"


def test_repository_supports_settings_table_string_primary_key():
    repo = repository()
    setting = repo.create(Setting(key="allow_package_speed", value="1"))
    assert repo.get(Setting, "allow_package_speed") == setting

    setting.value = "0"
    assert repo.update(setting)
    assert repo.get(Setting, "allow_package_speed").value == "0"


def test_transaction_rolls_back_nested_work_without_ending_outer_transaction():
    connection = sqlite3.connect(":memory:")
    connection.executescript(SCHEMA)
    connection.execute("INSERT INTO settings(key,value) VALUES('outer','before')")
    connection.commit()

    with transaction(connection):
        connection.execute("UPDATE settings SET value='after' WHERE key='outer'")
        try:
            with transaction(connection):
                connection.execute("INSERT INTO settings(key,value) VALUES('nested','discard')")
                raise RuntimeError("rollback nested work")
        except RuntimeError:
            pass
        assert connection.in_transaction
        assert connection.execute("SELECT value FROM settings WHERE key='outer'").fetchone()[0] == "after"
        assert connection.execute("SELECT 1 FROM settings WHERE key='nested'").fetchone() is None

    assert not connection.in_transaction
    assert connection.execute("SELECT value FROM settings WHERE key='outer'").fetchone()[0] == "after"
    connection.close()


def test_tenant_scoped_repository_hides_and_rejects_other_tenant_records():
    repo = repository()
    tenant_two = repo.create(Tenant(slug="second", name="Second", created_at="now"))
    first = TenantScopedRepository(repo, 1)
    second = TenantScopedRepository(repo, tenant_two.id)

    package = second.create(Package(name="Tenant two pass", price=50, created_at="now", tenant_id=1))
    assert package.tenant_id == tenant_two.id
    assert second.get(Package, package.id) == package
    assert first.get(Package, package.id) is None
    assert first.list(Package) == []
    assert not first.delete(Package, package.id)


def test_legacy_customer_rows_migrate_into_default_tenant(tmp_path):
    database_path = tmp_path / "legacy.sqlite"
    legacy = sqlite3.connect(database_path)
    legacy.execute("CREATE TABLE customers(id INTEGER PRIMARY KEY, phone TEXT UNIQUE NOT NULL, full_name TEXT DEFAULT '', active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL)")
    legacy.execute("INSERT INTO customers(id,phone,full_name,created_at) VALUES(7,'+254712345678','Existing customer','legacy-time')")
    legacy.commit()
    legacy.close()

    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.update(DATABASE=database_path, TIMEZONE="UTC", APP_NAME="Test network")
    init_db(app)
    with app.app_context():
        from database import connect
        db = connect()
        row = db.execute("SELECT id,phone,full_name,tenant_id FROM customers WHERE id=7").fetchone()
        assert tuple(row) == (7, "+254712345678", "Existing customer", 1)
        assert db.execute("SELECT name FROM tenants WHERE id=1").fetchone()["name"] == "Test network"
        assert db.execute("SELECT version FROM schema_migrations ORDER BY version").fetchall()[-1]["version"] == 4


def test_database_rejects_cross_tenant_subscription_relationship(tmp_path):
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.update(DATABASE=tmp_path / "tenant-relations.sqlite", TIMEZONE="UTC")
    init_db(app)
    with app.app_context():
        db = connect()
        now = "2026-01-01T00:00:00+00:00"
        tenant_two = db.execute("INSERT INTO tenants(slug,name,created_at) VALUES('second','Second',?)", (now,)).lastrowid
        customer_id = db.execute("INSERT INTO customers(phone,created_at) VALUES('+254712345678',?)", (now,)).lastrowid
        package_id = db.execute("INSERT INTO packages(name,price,duration_value,duration_unit,max_devices,created_at) VALUES('Daily',50,1,'days',1,?)", (now,)).lastrowid
        with pytest.raises(sqlite3.IntegrityError, match="tenant relationship mismatch"):
            db.execute(
                "INSERT INTO subscriptions(customer_id,package_id,status,package_name,price,duration_value,duration_unit,max_devices,starts_at,expires_at,created_at,tenant_id) VALUES(?,?,'active','Daily',50,1,'days',1,?,?,?,?)",
                (customer_id, package_id, now, now, now, tenant_two),
            )


def test_finance_role_can_read_payments_but_cannot_manage_packages(tmp_path):
    database_path = tmp_path / "finance.sqlite"
    client = admin_client(database_path)
    connection = sqlite3.connect(database_path)
    connection.execute("UPDATE tenant_memberships SET role='finance_manager' WHERE admin_id=1 AND tenant_id=1")
    connection.commit()
    connection.close()

    assert client.get("/admin/api/payments").status_code == 200
    assert client.get("/admin/api/reports/payments.csv").status_code == 200
    assert client.get("/admin/api/packages").status_code == 403
    denied = client.post("/admin/api/packages", json={"name": "Blocked", "price": 50}, headers={"X-CSRF-Token": "test-csrf"})
    assert denied.status_code == 403


def admin_client(database_path):
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.update(DATABASE=database_path, SECRET_KEY="test-secret-key", NETWORK_MODE="mock", SYSTEM_FREE_DAYS=36500)
    init_db(app)
    with app.app_context():
        connection = connect()
        connection.execute("UPDATE system_subscription SET paid_until='2099-01-01T00:00:00+00:00' WHERE id=1")
        connection.execute("INSERT INTO admins(id,username,password_hash,created_at) VALUES(1,'test-admin','test-hash','now')")
        connection.execute("INSERT INTO tenant_memberships(tenant_id,admin_id,role,created_at) VALUES(1,1,'network_owner','now')")
        connection.commit()
    app.register_blueprint(admin_bp)
    client = app.test_client()
    with client.session_transaction() as session:
        session["admin_id"] = 1
        session["tenant_id"] = 1
        session["role"] = "network_owner"
        session["csrf"] = "test-csrf"
    return client


def test_offer_api_uses_models_and_keeps_existing_package_table_independent(tmp_path):
    client = admin_client(tmp_path / "wifi.sqlite")
    headers = {"X-CSRF-Token": "test-csrf"}
    created = client.post("/admin/api/offers", json={
        "name": "Home 20 Mbps", "speed_mbps": 20, "monthly_price": 2500,
        "description": "Private connection", "active": True,
    }, headers=headers)
    assert created.status_code == 200

    offers = client.get("/admin/api/offers").get_json()
    assert offers[0]["monthly_price"] == 2500
    assert offers[0]["speed_mbps"] == 20

    package_response = client.post("/admin/api/packages", json={
        "name": "Public Daily", "price": 100, "duration_value": 1,
        "duration_unit": "days", "max_devices": 2, "active": True,
    }, headers=headers)
    assert package_response.status_code == 200
    package_data = client.get("/admin/api/packages").get_json()
    assert package_data["packages"][0]["name"] == "Public Daily"
    assert package_data["offers"][0]["name"] == "Home 20 Mbps"

    offer_id = offers[0]["id"]
    updated = client.post("/admin/api/offers", json={
        "id": offer_id, "name": "Home 20 Plus", "speed_mbps": 20,
        "monthly_price": 2750, "description": "Updated", "active": False,
    }, headers=headers)
    assert updated.status_code == 200
    assert client.get("/admin/api/offers").get_json()[0]["active"] == 0

    toggled = client.post(f"/admin/api/offers/{offer_id}/toggle", json={"csrf": "test-csrf"})
    assert toggled.status_code == 200
    assert client.get("/admin/api/offers").get_json()[0]["active"] == 1

    deleted = client.post(f"/admin/api/offers/{offer_id}/delete", json={"csrf": "test-csrf"})
    assert deleted.status_code == 200
    assert client.get("/admin/api/offers").get_json() == []
