from datetime import timedelta

from flask import Flask

from database import connect, init_db
from services import subscription


class FlakyNetwork:
    def __init__(self):
        self.fail = True
        self.revoked = []

    def sessions(self):
        return [{"mac": "02:00:00:00:00:01"}]

    def revoke(self, mac):
        if self.fail:
            raise RuntimeError("router offline")
        self.revoked.append(mac)

    def disconnect(self, mac):
        self.revoked.append(mac)


def _worker_app(path):
    app = Flask(__name__)
    app.config.update(DATABASE=path, TIMEZONE="UTC", APP_NAME="Test Wi-Fi")
    init_db(app)
    with app.app_context():
        db = connect()
        db.execute("INSERT INTO customers(phone,created_at) VALUES('+254700000001',?)", (subscription.stamp(),))
        db.execute("INSERT INTO packages(name,price,duration_value,duration_unit,max_devices,created_at) VALUES('Expired',100,1,'days',1,?)", (subscription.stamp(),))
        db.execute("INSERT INTO subscriptions(customer_id,package_id,status,package_name,price,duration_value,duration_unit,max_devices,starts_at,expires_at,created_at) VALUES(1,1,'active','Expired',100,1,'days',1,?,?,?)", (subscription.stamp(subscription.now()-timedelta(days=2)), subscription.stamp(subscription.now()-timedelta(days=1)), subscription.stamp()))
        db.execute("INSERT INTO devices(customer_id,mac,authorized,last_seen) VALUES(1,'02:00:00:00:00:01',1,?)", (subscription.stamp(),))
        db.commit()
    return app


def test_expiry_retries_router_failure_and_only_marks_after_revoke(tmp_path):
    app = _worker_app(tmp_path / "worker.sqlite")
    network = FlakyNetwork()
    with app.app_context():
        result = subscription.enforce_expirations(network)
        db = connect()
        assert result["retrying"] == 1
        assert db.execute("SELECT status FROM subscriptions WHERE id=1").fetchone()["status"] == "active"
        retry = db.execute("SELECT attempts,next_attempt_at FROM network_operation_retries WHERE device_id=1").fetchone()
        assert retry["attempts"] == 1
        db.execute("UPDATE network_operation_retries SET next_attempt_at=? WHERE device_id=1", (subscription.stamp(subscription.now()-timedelta(seconds=1)),))
        db.commit()
        network.fail = False
        result = subscription.enforce_expirations(network)
        assert result["expired"] == 1
        assert db.execute("SELECT status FROM subscriptions WHERE id=1").fetchone()["status"] == "expired"
        assert db.execute("SELECT count(*) FROM network_operation_retries").fetchone()[0] == 0
        assert network.revoked
