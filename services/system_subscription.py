"""Paystack verification and entitlement extension for system subscription charges."""
import re
from datetime import timedelta, datetime, timezone
from zoneinfo import ZoneInfo
from flask import current_app
from services import payment, subscription
from config import refresh_system_subscription_config


def is_active(db):
    refresh_system_subscription_config(current_app.config)
    row = db.execute("SELECT installed_at,paid_until FROM system_subscription WHERE id=1").fetchone()
    if not row:
        return False
    now = subscription.now()
    trial_until = local_time(row["installed_at"]) + timedelta(days=current_app.config["SYSTEM_FREE_DAYS"])
    paid_until = local_time(row["paid_until"]) if row["paid_until"] else None
    return now < trial_until or bool(paid_until and now < paid_until)


def normalize_phone(value):
    digits = re.sub(r"[\s()+\-]", "", str(value or ""))
    if re.fullmatch(r"0[17]\d{8}", digits):
        digits = "254" + digits[1:]
    elif re.fullmatch(r"[17]\d{8}", digits):
        digits = "254" + digits
    if not re.fullmatch(r"254[17]\d{8}", digits):
        raise ValueError("Invalid Kenyan phone number")
    return "+" + digits


def _utc_time(value, assume_timezone):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=assume_timezone)
    return parsed.astimezone(timezone.utc)


def local_time(value):
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=ZoneInfo(current_app.config["TIMEZONE"]))
    return parsed


def verify_payment(db, reference, transaction=None):
    refresh_system_subscription_config(current_app.config)
    subscription.expire_pending_payments(db)
    row = db.execute("SELECT * FROM system_subscription_payments WHERE reference=?", (reference,)).fetchone()
    if not row:
        return "not_found", "System payment not found"
    if row["status"] == "success":
        return "success", "System subscription payment already verified"
    timed_out = row["status"] == "failed" and str(row["message"] or "").startswith("Payment timed out after 4 minutes")
    if row["status"] != "pending" and not timed_out:
        return row["status"], row["message"] or "System subscription payment failed"
    key = current_app.config["SYSTEM_SUBSCRIPTION_PAYSTACK_SECRET_KEY"]
    if not key:
        return "unconfigured", "System subscription Paystack credentials are not configured"
    # The signed charge.success webhook includes the authoritative transaction
    # fields. Use its payload directly so a transient verify API failure cannot
    # leave an already-paid system subscription stuck in polling.
    result = transaction if transaction is not None else payment.verify(reference, secret_key=key)
    # A prompt can be approved after the local timeout. Paystack's
    # successful reference remains authoritative, so late confirmation must still
    # be able to recover this individual payment attempt.
    subscription.expire_pending_payments(db)
    row = db.execute("SELECT * FROM system_subscription_payments WHERE reference=?", (reference,)).fetchone()
    timed_out = row["status"] == "failed" and str(row["message"] or "").startswith("Payment timed out after 4 minutes")
    try:
        payment.validate_transaction_reference(result, reference)
    except payment.PaystackError as exc:
        return "failed", str(exc)
    paystack_succeeded = str(result.get("status", "")).lower() == "success"
    if row["status"] != "pending" and not (timed_out and paystack_succeeded):
        return row["status"], row["message"] or "System subscription payment failed"
    if not paystack_succeeded:
        if timed_out:
            return "failed", row["message"] or "Payment timed out after 4 minutes"
        state = str(result.get("status", "pending")).lower()
        mapped = "failed" if state in ("failed", "abandoned", "reversed") else "pending"
        message = result.get("gateway_response", "Payment not complete")[:240]
        db.execute("UPDATE system_subscription_payments SET status=?,message=?,updated_at=? WHERE reference=?", (mapped, message, subscription.stamp(), reference))
        db.commit()
        return mapped, message
    try:
        payment.validate_successful_transaction(result, reference, row["amount"])
    except payment.PaystackError as exc:
        message = str(exc)
        db.execute("UPDATE system_subscription_payments SET status='failed',message=?,updated_at=? WHERE reference=?", (message, subscription.stamp(), reference))
        db.commit()
        return "failed", message
    gateway_phone = (result.get("customer") or {}).get("phone")
    if gateway_phone:
        try:
            if normalize_phone(gateway_phone) != row["phone"]:
                return "failed", "Verified phone number does not match"
        except ValueError:
            return "failed", "Verified phone number is invalid"

    mpesa_reference = str(result.get("receipt_number") or "").strip().upper()
    provider_reference = str(result.get("id") or "").strip()
    paid_at = str(result.get("paid_at") or "").strip()[:40]
    # Follow the client payment path: save the verified receipt first, then
    # apply the entitlement in its own short, idempotent transaction.
    db.execute("UPDATE system_subscription_payments SET provider_reference=CASE WHEN ?<>'' THEN ? ELSE provider_reference END,mpesa_reference=CASE WHEN ?<>'' THEN ? ELSE mpesa_reference END,paid_at=CASE WHEN ?<>'' THEN ? ELSE paid_at END WHERE reference=?", (provider_reference, provider_reference, mpesa_reference, mpesa_reference, paid_at, paid_at, reference))
    db.commit()
    try:
        db.execute("BEGIN IMMEDIATE")
        current = db.execute("SELECT status,message FROM system_subscription_payments WHERE reference=?", (reference,)).fetchone()
        if current["status"] == "success":
            db.commit()
            return "success", "System subscription payment already verified"
        current_timed_out = current["status"] == "failed" and str(current["message"] or "").startswith("Payment timed out after 4 minutes")
        if current["status"] != "pending" and not current_timed_out:
            db.commit()
            return current["status"], current["message"] or "System subscription payment failed"
        now = subscription.now()
        license_row = db.execute("SELECT installed_at,paid_until FROM system_subscription WHERE id=1").fetchone()
        paid_until = local_time(license_row["paid_until"]) if license_row["paid_until"] else now
        trial_until = local_time(license_row["installed_at"]) + timedelta(days=current_app.config["SYSTEM_FREE_DAYS"])
        paid_until = max(now, paid_until, trial_until) + timedelta(days=30)
        if provider_reference:
            transaction_owner = db.execute("SELECT reference FROM system_subscription_payments WHERE provider_reference=? AND status='success' AND reference<>? LIMIT 1", (provider_reference, reference)).fetchone()
            if transaction_owner:
                db.rollback()
                return "failed", "This Paystack transaction has already been counted for another system payment."
        db.execute("UPDATE system_subscription SET paid_until=?,updated_at=? WHERE id=1", (subscription.stamp(paid_until), subscription.stamp(now)))
        db.execute("UPDATE system_subscription_payments SET status='success',message='System subscription active for 30 days',updated_at=? WHERE reference=?", (subscription.stamp(now), reference))
        db.execute("INSERT INTO audit_logs(actor,action,detail,created_at) VALUES('admin','system.subscription.paid',?,?)", (reference, subscription.stamp(now)))
        db.commit()
        return "success", "System subscription active for 30 days"
    except Exception:
        db.rollback()
        raise


def reconcile_payment(db, reference, receipt, phone, amount_minor, sms_paid_at):
    """Re-check a timed-out system charge against both Paystack and its M-Pesa receipt."""
    refresh_system_subscription_config(current_app.config)
    row = db.execute("SELECT * FROM system_subscription_payments WHERE reference=?", (reference,)).fetchone()
    if not row:
        return "not_found", "System payment not found"
    if row["status"] == "failed" and not str(row["message"] or "").startswith("Payment timed out after 4 minutes"):
        return "failed", "This system payment was declined by Paystack and cannot be recovered from this receipt."
    if row["status"] not in ("pending", "failed", "success"):
        return row["status"], row["message"] or "This system payment cannot be reconciled"
    try:
        if normalize_phone(row["phone"]) != phone:
            return "failed", "The M-Pesa phone number does not match this system payment."
    except ValueError:
        return "failed", "The phone number on this system payment is invalid."
    if round(row["amount"] * 100) != amount_minor:
        return "failed", "The M-Pesa amount does not match this system payment."
    saved_receipt = str(row["mpesa_reference"] or "").strip().upper()
    if saved_receipt and saved_receipt != receipt:
        return "failed", "The M-Pesa receipt does not match this system payment."

    key = current_app.config["SYSTEM_SUBSCRIPTION_PAYSTACK_SECRET_KEY"]
    if not key:
        return "unconfigured", "System subscription Paystack credentials are not configured"
    result = payment.verify(reference, secret_key=key)
    try:
        payment.validate_transaction_reference(result, reference)
    except payment.PaystackError as exc:
        return "failed", str(exc)
    if str(result.get("status", "")).lower() != "success":
        return "pending", "Paystack has not confirmed this payment yet. Check the M-Pesa receipt and try again shortly."
    try:
        payment.validate_successful_transaction(result, reference, row["amount"])
    except payment.PaystackError as exc:
        return "failed", f"Paystack's verified amount or currency does not match the M-Pesa message. ({exc})"
    gateway_phone = (result.get("customer") or {}).get("phone")
    if gateway_phone:
        try:
            if normalize_phone(gateway_phone) != phone:
                return "failed", "Paystack's verified phone number does not match the M-Pesa message."
        except ValueError:
            return "failed", "Paystack returned an invalid phone number."
    gateway_receipt = str(result.get("receipt_number") or "").strip().upper()
    if gateway_receipt and gateway_receipt != receipt:
        return "failed", "Paystack's M-Pesa receipt does not match the message you pasted."

    gateway_paid_at = str(result.get("paid_at") or "").strip()
    if gateway_paid_at:
        try:
            gateway_time = datetime.fromisoformat(gateway_paid_at.replace("Z", "+00:00"))
            if gateway_time.tzinfo is None:
                gateway_time = gateway_time.replace(tzinfo=timezone.utc)
            if abs((gateway_time.astimezone(timezone.utc) - sms_paid_at.astimezone(timezone.utc)).total_seconds()) > 600:
                return "failed", "The transaction time in the M-Pesa message does not match Paystack's record."
        except ValueError:
            return "failed", "Paystack returned an invalid payment time."
    else:
        created_time = _utc_time(row["created_at"], ZoneInfo(current_app.config["TIMEZONE"]))
        if not created_time or abs((created_time - sms_paid_at.astimezone(timezone.utc)).total_seconds()) > 600:
            return "failed", "The transaction time in the M-Pesa message does not match this system payment."

    db.execute("BEGIN IMMEDIATE")
    current = db.execute("SELECT status,message,created_at,mpesa_reference FROM system_subscription_payments WHERE reference=?", (reference,)).fetchone()
    if current["status"] == "success":
        if current["mpesa_reference"] and current["mpesa_reference"].upper() != receipt:
            db.rollback()
            return "failed", "A different M-Pesa receipt is already linked to this payment."
        db.execute("UPDATE system_subscription_payments SET mpesa_reference=? WHERE reference=? AND mpesa_reference=''", (receipt, reference))
        db.commit()
        return "success", "This system payment was already verified."
    if current["status"] == "pending" and current["created_at"] <= subscription.stamp(subscription.now() - timedelta(minutes=4)):
        timeout_message = "Payment timed out after 4 minutes"
        db.execute("UPDATE system_subscription_payments SET status='failed',message=?,updated_at=? WHERE reference=? AND status='pending'", (timeout_message, subscription.stamp(), reference))
        current = db.execute("SELECT status,message,created_at,mpesa_reference FROM system_subscription_payments WHERE reference=?", (reference,)).fetchone()
    if current["status"] == "failed" and not str(current["message"] or "").startswith("Payment timed out after 4 minutes"):
        db.rollback()
        return "failed", "This system payment can no longer be reconciled."
    if current["status"] not in ("pending", "failed"):
        db.rollback()
        return current["status"], current["message"] or "This system payment cannot be reconciled"
    provider_reference = str(result.get("id") or "").strip()
    duplicate = db.execute("SELECT reference FROM system_subscription_payments WHERE provider_reference=? AND status='success' AND reference<>? LIMIT 1", (provider_reference, reference)).fetchone() if provider_reference else None
    if duplicate:
        db.rollback()
        return "failed", "This Paystack transaction is already linked to another system payment."

    now = subscription.now()
    license_row = db.execute("SELECT installed_at,paid_until FROM system_subscription WHERE id=1").fetchone()
    paid_until = local_time(license_row["paid_until"]) if license_row["paid_until"] else now
    trial_until = local_time(license_row["installed_at"]) + timedelta(days=current_app.config["SYSTEM_FREE_DAYS"])
    paid_until = max(now, paid_until, trial_until) + timedelta(days=30)
    paid_at = str(result.get("paid_at") or subscription.stamp(now))[:40]
    db.execute("UPDATE system_subscription SET paid_until=?,updated_at=? WHERE id=1", (subscription.stamp(paid_until), subscription.stamp(now)))
    db.execute("UPDATE system_subscription_payments SET status='success',provider_reference=CASE WHEN ?<>'' THEN ? ELSE provider_reference END,mpesa_reference=?,paid_at=?,message='M-Pesa receipt verified; system access extended for 30 days',updated_at=? WHERE reference=?", (provider_reference, provider_reference, receipt, paid_at, subscription.stamp(now), reference))
    db.execute("INSERT INTO audit_logs(actor,action,detail,created_at) VALUES('admin','system.subscription.reconciled',?,?)", (reference, subscription.stamp(now)))
    db.commit()
    return "success", "M-Pesa receipt verified. System access is active for 30 days."


def recover_from_paystack(db, receipt, phone, amount_minor, sms_paid_at):
    """Find a successful Paystack transaction by its M-Pesa receipt and apply it once."""
    refresh_system_subscription_config(current_app.config)
    expected_minor = round(current_app.config["SYSTEM_SUBSCRIPTION_AMOUNT"] * 100)
    if amount_minor != expected_minor:
        return "failed", "The M-Pesa amount does not match the system subscription amount."
    key = current_app.config["SYSTEM_SUBSCRIPTION_PAYSTACK_SECRET_KEY"]
    if not key:
        return "unconfigured", "System subscription Paystack credentials are not configured."

    paid_at = sms_paid_at.astimezone(timezone.utc)
    params = {
        "status": "success",
        "amount": amount_minor,
        "from": (paid_at - timedelta(minutes=10)).isoformat(timespec="seconds"),
        "to": (paid_at + timedelta(minutes=10)).isoformat(timespec="seconds"),
        "perPage": 100,
        "page": 1,
    }
    transactions = []
    for page in range(1, 4):
        params["page"] = page
        page_rows = payment.list_transactions(secret_key=key, **params)
        if not isinstance(page_rows, list):
            break
        transactions.extend(page_rows)
        if len(page_rows) < params["perPage"]:
            break

    matches = []
    for transaction in transactions:
        if (str(transaction.get("status", "")).lower() != "success"
                or int(transaction.get("amount", -1)) != expected_minor
                or str(transaction.get("currency", "")).upper() != "KES"
                or str(transaction.get("receipt_number") or "").strip().upper() != receipt):
            continue
        transaction_time = _utc_time(transaction.get("paid_at"), timezone.utc)
        if not transaction_time or abs((transaction_time - paid_at).total_seconds()) > 600:
            continue
        gateway_phone = (transaction.get("customer") or {}).get("phone")
        if gateway_phone:
            try:
                if normalize_phone(gateway_phone) != phone:
                    continue
            except ValueError:
                continue
        reference = str(transaction.get("reference") or "").strip()
        if reference:
            matches.append(transaction)
    if not matches:
        return "not_found", "Paystack has no successful system subscription transaction matching this M-Pesa receipt and amount."
    if len(matches) > 1:
        return "ambiguous", "More than one successful Paystack transaction matches this receipt. Contact the system administrator."

    transaction = matches[0]
    reference = str(transaction["reference"])
    db.execute("BEGIN IMMEDIATE")
    used = db.execute("SELECT reference FROM system_subscription_payments WHERE upper(mpesa_reference)=? AND status='success' LIMIT 1", (receipt,)).fetchone()
    if used:
        db.commit()
        return "already_used", "This M-Pesa transaction has already been counted. No extra days were added."

    existing = db.execute("SELECT * FROM system_subscription_payments WHERE reference=?", (reference,)).fetchone()
    now = subscription.now()
    if existing and existing["status"] == "success":
        db.execute("UPDATE system_subscription_payments SET mpesa_reference=?,paid_at=?,updated_at=? WHERE reference=?", (receipt, str(transaction.get("paid_at") or "")[:40], subscription.stamp(now), reference))
        db.commit()
        return "already_used", "This Paystack transaction was already counted. No extra days were added."

    license_row = db.execute("SELECT installed_at,paid_until FROM system_subscription WHERE id=1").fetchone()
    paid_until = local_time(license_row["paid_until"]) if license_row["paid_until"] else now
    trial_until = local_time(license_row["installed_at"]) + timedelta(days=current_app.config["SYSTEM_FREE_DAYS"])
    paid_until = max(now, paid_until, trial_until) + timedelta(days=30)
    paid_at_value = str(transaction.get("paid_at") or subscription.stamp(now))[:40]
    if existing:
        db.execute("UPDATE system_subscription_payments SET provider_reference=?,mpesa_reference=?,phone=?,amount=?,status='success',message='M-Pesa receipt verified; system access extended for 30 days',paid_at=?,updated_at=? WHERE reference=?", (str(transaction.get("id") or ""), receipt, phone, current_app.config["SYSTEM_SUBSCRIPTION_AMOUNT"], paid_at_value, subscription.stamp(now), reference))
    else:
        db.execute("INSERT INTO system_subscription_payments(reference,provider_reference,mpesa_reference,phone,amount,status,message,paid_at,created_at,updated_at) VALUES(?,?,?,?,?,'success','M-Pesa receipt verified; system access extended for 30 days',?,?,?)", (reference, str(transaction.get("id") or ""), receipt, phone, current_app.config["SYSTEM_SUBSCRIPTION_AMOUNT"], paid_at_value, subscription.stamp(now), subscription.stamp(now)))
    db.execute("UPDATE system_subscription SET paid_until=?,updated_at=? WHERE id=1", (subscription.stamp(paid_until), subscription.stamp(now)))
    db.execute("INSERT INTO audit_logs(actor,action,detail,created_at) VALUES('admin','system.subscription.reconciled',?,?)", (reference, subscription.stamp(now)))
    db.commit()
    return "success", "M-Pesa transaction verified with Paystack. System access is active for 30 days."
