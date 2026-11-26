"""Subscription dates, validation, code generation and expiry."""
import secrets
import socket
import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from flask import current_app
from database import connect, transaction


def now():
    return datetime.now(ZoneInfo(current_app.config["TIMEZONE"]))


def stamp(value=None):
    return (value or now()).isoformat(timespec="seconds")


def expiry(start, value, unit):
    factors = {"minutes": timedelta(minutes=value), "hours": timedelta(hours=value), "days": timedelta(days=value), "weeks": timedelta(weeks=value), "months": timedelta(days=30 * value)}
    return start + factors[unit]


def new_code(db):
    for _ in range(30):
        code = f"{secrets.randbelow(100_000_000):08d}"
        if not db.execute("SELECT 1 FROM reconnection_codes WHERE code=? AND status='active'", (code,)).fetchone():
            return code
    raise RuntimeError("Unable to allocate a unique reconnection code")


def expire_pending_payments(db=None):
    """Expire unconfirmed customer and system payment prompts after four minutes."""
    db = db or connect()
    current = now()
    cutoff = stamp(current - timedelta(minutes=4))
    updated = stamp(current)
    message = "Payment timed out after 4 minutes"
    customer_changes = db.execute(
        "UPDATE payments SET status='failed',message=?,updated_at=? WHERE status='pending' AND created_at<=?",
        (message, updated, cutoff),
    ).rowcount
    system_changes = db.execute(
        "UPDATE system_subscription_payments SET status='failed',message=?,updated_at=? WHERE status='pending' AND created_at<=?",
        (message, updated, cutoff),
    ).rowcount
    if customer_changes or system_changes:
        db.commit()
    return customer_changes + system_changes


def activate(db, payment, verified=True, manual=False):
    """Idempotent payment activation. Caller owns transaction."""
    if not verified and not manual:
        raise ValueError("Payment must be verified before activation")
    if payment["subscription_id"]:
        return payment["subscription_id"]
    pkg = payment
    start = now()
    end = expiry(start, pkg["duration_value"], pkg["duration_unit"])
    cur = db.execute("INSERT INTO subscriptions(customer_id,package_id,status,package_name,price,duration_value,duration_unit,max_devices,speed_mbps,starts_at,expires_at,created_at,manual) VALUES(?,?,'active',?,?,?,?,?,?,?,?,?,?)", (payment["customer_id"], payment["package_id"], pkg["package_name"], pkg["amount"], pkg["duration_value"], pkg["duration_unit"], pkg["max_devices"], pkg["speed_mbps"], stamp(start), stamp(end), stamp(start), int(manual)))
    sid = cur.lastrowid
    code = new_code(db)
    db.execute("INSERT INTO reconnection_codes(customer_id,subscription_id,code,created_at,expires_at) VALUES(?,?,?,?,?)", (payment["customer_id"], sid, code, stamp(), stamp(end)))
    db.execute("UPDATE payments SET subscription_id=?,status='success',verified=?,updated_at=? WHERE id=?", (sid, int(verified), stamp(), payment["id"]))
    return sid


def enforce_expirations(adapter):
    db = connect()
    expire_pending_payments(db)
    owner = f"{socket.gethostname()}:{uuid.uuid4().hex}"
    acquired = False
    with transaction(db, immediate=True):
        lease = db.execute("SELECT expires_at FROM worker_leases WHERE name='subscription-expiry'").fetchone()
        if not lease or lease["expires_at"] <= stamp():
            db.execute("INSERT INTO worker_leases(name,owner,expires_at) VALUES('subscription-expiry',?,?) ON CONFLICT(name) DO UPDATE SET owner=excluded.owner,expires_at=excluded.expires_at", (owner, stamp(now() + timedelta(seconds=45))))
            acquired = True
    if not acquired:
        return {"skipped": True, "expired": 0, "retrying": 0}
    expired_count = retrying = 0
    try:
        current = stamp()
        expired = db.execute("SELECT * FROM subscriptions WHERE status='active' AND expires_at<=?", (current,)).fetchall()
        try:
            sessions = adapter.sessions()
            active_macs = {str(row.get("mac", "")).upper() for row in sessions}
        except Exception:
            active_macs = set()
        for sub in expired:
            devices = db.execute("SELECT * FROM devices WHERE customer_id=? AND authorized=1", (sub["customer_id"],)).fetchall()
            failed = False
            for device in devices:
                retry = db.execute("SELECT attempts,next_attempt_at FROM network_operation_retries WHERE device_id=?", (device["id"],)).fetchone()
                if retry and retry["next_attempt_at"] > current:
                    failed = True
                    continue
                try:
                    adapter.revoke(device["mac"])
                    if device["mac"].upper() in active_macs:
                        adapter.disconnect(device["mac"])
                    with transaction(db):
                        db.execute("UPDATE devices SET authorized=0 WHERE id=?", (device["id"],))
                        db.execute("DELETE FROM network_operation_retries WHERE device_id=?", (device["id"],))
                except Exception as exc:
                    attempts = (retry["attempts"] if retry else 0) + 1
                    delay = min(3600, 5 * (2 ** min(attempts - 1, 9)))
                    with transaction(db):
                        db.execute("INSERT INTO network_operation_retries(device_id,attempts,next_attempt_at,last_error,updated_at) VALUES(?,?,?,?,?) ON CONFLICT(device_id) DO UPDATE SET attempts=excluded.attempts,next_attempt_at=excluded.next_attempt_at,last_error=excluded.last_error,updated_at=excluded.updated_at", (device["id"], attempts, stamp(now() + timedelta(seconds=delay)), str(exc)[:500], stamp()))
                    failed = True
                    retrying += 1
            if failed:
                continue
            with transaction(db):
                db.execute("UPDATE subscriptions SET status='expired' WHERE id=? AND status='active'", (sub["id"],))
                db.execute("UPDATE reconnection_codes SET status='expired' WHERE subscription_id=? AND status='active'", (sub["id"],))
                db.execute("INSERT INTO audit_logs(actor,action,detail,created_at) VALUES('system','subscription.expired',?,?)", (str(sub["id"]), stamp()))
            expired_count += 1
        return {"skipped": False, "expired": expired_count, "retrying": retrying}
    finally:
        with transaction(db, immediate=True):
            db.execute("DELETE FROM worker_leases WHERE name='subscription-expiry' AND owner=?", (owner,))
