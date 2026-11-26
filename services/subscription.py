"""Subscription dates, validation, code generation and expiry."""
import secrets
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from flask import current_app
from database import connect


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
    expired = db.execute("SELECT * FROM subscriptions WHERE status='active' AND expires_at<=?", (stamp(),)).fetchall()
    for sub in expired:
        devices = db.execute("SELECT * FROM devices WHERE customer_id=? AND authorized=1", (sub["customer_id"],)).fetchall()
        for device in devices:
            adapter.revoke(device["mac"])
            db.execute("UPDATE devices SET authorized=0 WHERE id=?", (device["id"],))
        db.execute("UPDATE subscriptions SET status='expired' WHERE id=?", (sub["id"],))
        db.execute("UPDATE reconnection_codes SET status='expired' WHERE subscription_id=? AND status='active'", (sub["id"],))
        db.execute("INSERT INTO audit_logs(actor,action,detail,created_at) VALUES('system','subscription.expired',?,?)", (str(sub["id"]), stamp()))
    db.commit()
