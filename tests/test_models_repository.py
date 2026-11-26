import sqlite3

from flask import Flask

from config import Config
from database import SCHEMA, transaction
from models import Package, PrivateOffer, Setting
from repositories import SQLiteRepository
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


def admin_client(database_path):
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.update(DATABASE=database_path, SECRET_KEY="test-secret-key", NETWORK_MODE="mock", SYSTEM_FREE_DAYS=36500)
    init_db(app)
    connection = sqlite3.connect(database_path)
    connection.execute("UPDATE system_subscription SET paid_until='2099-01-01T00:00:00+00:00' WHERE id=1")
    connection.commit()
    connection.close()
    app.register_blueprint(admin_bp)
    client = app.test_client()
    with client.session_transaction() as session:
        session["admin_id"] = 1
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
