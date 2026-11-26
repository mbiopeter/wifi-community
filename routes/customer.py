import re
import secrets
import hmac
import hashlib
import string
import sqlite3
from datetime import timedelta, timezone
from datetime import datetime
from zoneinfo import ZoneInfo
from flask import Blueprint, current_app, jsonify, render_template, request
from database import connect, transaction
from services import payment, subscription
from services.system_subscription import is_active as system_subscription_active
from services.network import get_network

bp = Blueprint("customer", __name__)


def normalize_phone(value):
    digits = re.sub(r"[\s()\-]", "", str(value or ""))
    if digits.startswith("+"):
        digits = digits[1:]
    if re.fullmatch(r"0[17]\d{8}", digits):
        digits = "254" + digits[1:]
    if re.fullmatch(r"[17]\d{8}", digits):
        digits = "254" + digits
    if not re.fullmatch(r"254[17]\d{8}", digits):
        raise ValueError("Enter a valid Kenyan mobile number")
    return "+" + digits


def new_payment_reference(db):
    alphabet = string.ascii_uppercase + string.digits
    for _ in range(30):
        reference = "".join(secrets.choice(alphabet) for _ in range(10))
        if not db.execute("SELECT 1 FROM payments WHERE reference=?", (reference,)).fetchone():
            return reference
    raise RuntimeError("Unable to allocate a unique payment reference")


def parse_mpesa_message(message):
    """Extract receipt, KSH amount, and DD/MM/YY transaction time from M-Pesa SMS text."""
    if not isinstance(message, str) or not message.strip() or len(message) > 4000:
        raise ValueError("Paste the full M-Pesa confirmation message")
    receipt = re.search(r"\b([A-Z0-9]{10})\s+Confirmed\b", message, re.IGNORECASE)
    amount = re.search(r"\b(?:Kshs?|KES)\.?\s*([\d,]+(?:\.\d{1,2})?)", message, re.IGNORECASE)
    timestamp = re.search(r"\bon\s+(\d{1,2})/(\d{1,2})/(\d{2,4})\s+at\s+(\d{1,2}):(\d{2})\s*(AM|PM)?\b", message, re.IGNORECASE)
    if not receipt or not amount or not timestamp:
        raise ValueError("We could not read the receipt code, Ksh amount, and date/time. Paste the full successful M-Pesa message.")
    day, month, year, hour, minute = (int(value) if value else 0 for value in timestamp.groups()[:5])
    if year < 100:
        year += 2000
    meridiem = (timestamp.group(6) or "").upper()
    if meridiem:
        if not 1 <= hour <= 12:
            raise ValueError("The time in the M-Pesa message is invalid")
        hour = hour % 12 + (12 if meridiem == "PM" else 0)
    try:
        paid_at = datetime(year, month, day, hour, minute, tzinfo=ZoneInfo(current_app.config["TIMEZONE"]))
    except ValueError as exc:
        raise ValueError("The date/time in the M-Pesa message is invalid") from exc
    paid_amount = int(round(float(amount.group(1).replace(",", "")) * 100))
    return receipt.group(1).upper(), paid_amount, paid_at


@bp.get("/")
def landing():
    db = connect()
    packages = db.execute("SELECT * FROM packages WHERE active=1 AND archived=0 ORDER BY price").fetchall()
    speed_setting = db.execute("SELECT value FROM settings WHERE key='allow_package_speed'").fetchone()
    return render_template("customer/index.html", packages=packages, allow_package_speed=bool(speed_setting and speed_setting["value"] == "1"))


@bp.get("/api/packages")
def packages():
    db = connect()
    speed_setting = db.execute("SELECT value FROM settings WHERE key='allow_package_speed'").fetchone()
    speed_enabled = bool(speed_setting and speed_setting["value"] == "1")
    rows = db.execute("SELECT id,name,description,price,duration_value,duration_unit,max_devices,speed_mbps FROM packages WHERE active=1 AND archived=0 ORDER BY price").fetchall()
    if not speed_enabled:
        return jsonify([{key: value for key, value in dict(row).items() if key != "speed_mbps"} for row in rows])
    return jsonify([dict(r) for r in rows])


@bp.get("/api/portal")
def portal_profile():
    values = {row["key"]: row["value"] for row in connect().execute("SELECT key,value FROM settings").fetchall()}
    resolve_enabled = str(values.get("auto_resolve", "0")).strip().lower() in ("1", "true", "yes", "on")
    return jsonify(wifi_name=values.get("wifi_name", current_app.config["WIFI_NAME"]), support_phone=values.get("support_phone", current_app.config["SUPPORT_PHONE"]), support_email=values.get("support_email", current_app.config["SUPPORT_EMAIL"]), auto_resolve=resolve_enabled)


@bp.post("/api/payments")
def initiate_payment():
    db = connect()
    if not system_subscription_active(db):
        return jsonify(error="This Wi-Fi system is under maintenance. Contact the system administrator."), 503
    body = request.get_json(silent=True) or {}
    try:
        phone = normalize_phone(body.get("phone", ""))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    try:
        package_id = int(body.get("package_id", ""))
    except (TypeError, ValueError):
        return jsonify(error="Choose an available package"), 400
    pkg = db.execute("SELECT * FROM packages WHERE id=? AND active=1 AND archived=0", (package_id,)).fetchone()
    if not pkg or pkg["price"] <= 0:
        return jsonify(error="This package is unavailable"), 400
    speed_setting = db.execute("SELECT value FROM settings WHERE key='allow_package_speed'").fetchone()
    package_speed = pkg["speed_mbps"] if speed_setting and speed_setting["value"] == "1" else None
    support_email_row = db.execute("SELECT value FROM settings WHERE key='support_email'").fetchone()
    support_email = (support_email_row["value"] if support_email_row else current_app.config["SUPPORT_EMAIL"]).strip()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", support_email):
        return jsonify(error="Payments are unavailable until a valid support email is configured."), 503
    now = subscription.stamp()
    customer = db.execute("SELECT * FROM customers WHERE phone=?", (phone,)).fetchone()
    if customer and not customer["active"]:
        return jsonify(error="This customer account is suspended"), 403
    if not customer:
        cur = db.execute("INSERT INTO customers(phone,created_at) VALUES(?,?)", (phone, now))
        cid = cur.lastrowid
    else:
        cid = customer["id"]
        recent = db.execute("SELECT reference,message FROM payments WHERE customer_id=? AND package_id=? AND status='pending' AND created_at>=? ORDER BY id DESC LIMIT 1", (cid, pkg["id"], subscription.stamp(subscription.now() - timedelta(seconds=45)))).fetchone()
        if recent:
            return jsonify(reference=recent["reference"], status="pending", message=recent["message"] or "This payment request is already being processed."), 202
    ref = new_payment_reference(db)
    try:
        db.execute("INSERT INTO payments(customer_id,package_id,amount,phone,package_name,duration_value,duration_unit,max_devices,speed_mbps,reference,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,'pending',?,?)", (cid, pkg["id"], pkg["price"], phone, pkg["name"], pkg["duration_value"], pkg["duration_unit"], pkg["max_devices"], package_speed, ref, now, now))
        db.commit()
        data = payment.charge(support_email, phone, pkg["price"], ref, {"customer_id": cid, "package_id": pkg["id"]})
        db.execute("UPDATE payments SET provider_reference=?,message=?,updated_at=? WHERE reference=?", (str(data.get("id", "")), data.get("display_text", "Approve the M-Pesa prompt on your phone"), subscription.stamp(), ref))
        db.commit()
        subscription.expire_pending_payments(db)
        current = db.execute("SELECT status,message FROM payments WHERE reference=?", (ref,)).fetchone()
        return jsonify(reference=ref, status=current["status"], message=current["message"] or data.get("display_text") or "Payment request sent. Approve it on your phone."), 202
    except payment.PaystackError as exc:
        if exc.uncertain:
            db.execute("UPDATE payments SET message=?,updated_at=? WHERE reference=?", (str(exc)[:240], subscription.stamp(), ref))
            db.commit()
            subscription.expire_pending_payments(db)
            current = db.execute("SELECT status,message FROM payments WHERE reference=?", (ref,)).fetchone()
            return jsonify(reference=ref, status=current["status"], message=current["message"] or "We are checking the payment request. Keep this page open."), 202
        db.execute("UPDATE payments SET status='failed',message=?,updated_at=? WHERE reference=?", (str(exc)[:240], subscription.stamp(), ref))
        db.commit()
        return jsonify(error=str(exc)), 502
    except Exception as exc:
        db.execute("UPDATE payments SET status='failed',message=?,updated_at=? WHERE reference=?", (str(exc)[:240], subscription.stamp(), ref))
        db.commit()
        return jsonify(error=str(exc)), 502


def verify_and_apply(ref):
    db = connect()
    subscription.expire_pending_payments(db)
    pay = db.execute("SELECT p.*,c.active customer_active FROM payments p JOIN customers c ON c.id=p.customer_id WHERE p.reference=?", (ref,)).fetchone()
    if not pay:
        return None, "Payment not found"
    timed_out = pay["status"] == "failed" and str(pay["message"] or "").startswith("Payment timed out after 4 minutes")
    if pay["status"] in ("failed", "cancelled", "abandoned", "expired") and not timed_out:
        return pay, None
    if pay["subscription_id"]:
        if pay["mpesa_reference"] and pay["paid_at"]:
            return pay, None
        result = payment.verify(ref)
        try:
            payment.validate_successful_transaction(result, ref, pay["amount"])
        except payment.PaystackError as exc:
            return pay, str(exc)
        if not result.get("receipt_number") and not result.get("paid_at"):
            return pay, None
        _save_gateway_receipt(db, ref, result)
        return db.execute("SELECT * FROM payments WHERE reference=?", (ref,)).fetchone(), None
    result = payment.verify(ref)
    try:
        payment.validate_transaction_reference(result, ref)
    except payment.PaystackError as exc:
        return None, str(exc)
    subscription.expire_pending_payments(db)
    pay = db.execute("SELECT p.*,c.active customer_active FROM payments p JOIN customers c ON c.id=p.customer_id WHERE p.reference=?", (ref,)).fetchone()
    timed_out = pay["status"] == "failed" and str(pay["message"] or "").startswith("Payment timed out after 4 minutes")
    if pay["status"] != "pending" and not (timed_out and str(result.get("status", "")).lower() == "success"):
        return pay, None
    if str(result.get("status", "")).lower() != "success":
        state = str(result.get("status", "pending")).lower()
        mapped = "failed" if state in ("failed", "abandoned", "reversed") else "pending"
        if state in ("abandoned", "cancelled", "expired"):
            mapped = state
        message = str(result.get("gateway_response") or "Payment not complete")[:240]
        db.execute("UPDATE payments SET status=?,message=?,updated_at=? WHERE reference=?", (mapped, message, subscription.stamp(), ref))
        db.commit()
        return db.execute("SELECT * FROM payments WHERE reference=?", (ref,)).fetchone(), None
    try:
        payment.validate_successful_transaction(result, ref, pay["amount"])
    except payment.PaystackError as exc:
        db.execute("UPDATE payments SET status='failed',message=?,updated_at=? WHERE reference=? AND status IN ('pending','failed')", (str(exc)[:240], subscription.stamp(), ref))
        db.commit()
        return None, str(exc)
    if not pay["customer_active"]:
        return None, "Customer account is suspended"
    gateway_phone = (result.get("customer") or {}).get("phone")
    if gateway_phone:
        try:
            if normalize_phone(gateway_phone) != pay["phone"]:
                return None, "Verified phone number does not match this payment"
        except ValueError:
            return None, "Verified phone number is invalid"
    _save_gateway_receipt(db, ref, result)
    try:
        with transaction(db, immediate=True):
            pay = db.execute("SELECT p.* FROM payments p WHERE p.reference=?", (ref,)).fetchone()
            timed_out = pay["status"] == "failed" and str(pay["message"] or "").startswith("Payment timed out after 4 minutes")
            if pay["status"] != "pending" and not timed_out:
                return pay, None
            customer = db.execute("SELECT active FROM customers WHERE id=?", (pay["customer_id"],)).fetchone()
            if not customer or not customer["active"]:
                return None, "Customer account is suspended"
            timeout_cutoff = subscription.stamp(subscription.now() - timedelta(minutes=4))
            if pay["status"] == "pending" and pay["created_at"] <= timeout_cutoff:
                db.execute("UPDATE payments SET status='failed',message='Payment timed out after 4 minutes',updated_at=? WHERE id=? AND status='pending'", (subscription.stamp(), pay["id"]))
                return db.execute("SELECT * FROM payments WHERE id=?", (pay["id"],)).fetchone(), None
            subscription.activate(db, pay, verified=True)
            # Device authorization occurs at reconnect time when the router identifies a MAC.
            return db.execute("SELECT * FROM payments WHERE id=?", (pay["id"],)).fetchone(), None
    except Exception:
        db.rollback()
        raise


def _save_gateway_receipt(db, ref, result):
    receipt = str(result.get("receipt_number") or "").strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{6,24}", receipt):
        receipt = ""
    paid_at = str(result.get("paid_at") or "").strip()[:40]
    db.execute("UPDATE payments SET mpesa_reference=CASE WHEN ?<>'' THEN ? ELSE mpesa_reference END,paid_at=CASE WHEN ?<>'' THEN ? ELSE paid_at END WHERE reference=?", (receipt, receipt, paid_at, paid_at, ref))
    db.commit()


@bp.get("/api/payments/<ref>")
def payment_status(ref):
    db = connect()
    row = db.execute("SELECT * FROM payments WHERE reference=?", (ref,)).fetchone()
    if not row:
        return jsonify(error="Payment not found"), 404
    if row["status"] == "pending":
        try:
            row, error = verify_and_apply(ref)
            if error:
                return jsonify(error=error), 400
        except Exception as exc:
            current_app.logger.warning("Payment verification failed: %s", exc)
    row = db.execute("SELECT p.*,s.package_name,s.expires_at,s.max_devices,c.code FROM payments p LEFT JOIN subscriptions s ON s.id=p.subscription_id LEFT JOIN reconnection_codes c ON c.subscription_id=s.id WHERE p.reference=?", (ref,)).fetchone()
    return jsonify({k: row[k] for k in row.keys()})


@bp.post("/api/payments/claim")
def claim_payment():
    db = connect()
    enabled = db.execute("SELECT value FROM settings WHERE key='auto_resolve'").fetchone()
    if not enabled or enabled["value"] != "1":
        return jsonify(error="Automatic payment recovery is not enabled"), 404
    body = request.get_json(silent=True) or {}
    try:
        phone = normalize_phone(body.get("phone", ""))
        receipt, amount_minor, sms_paid_at = parse_mpesa_message(body.get("message", ""))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400

    # The M-Pesa receipt identifies the transaction. Filter to confirmed records first
    # so other pending/failed attempts made from the same phone cannot shadow it.
    receipt_rows = db.execute("SELECT p.* FROM payments p WHERE upper(p.mpesa_reference)=? AND p.status='success' AND p.verified=1 ORDER BY p.id DESC", (receipt,)).fetchall()
    if receipt_rows:
        candidates = receipt_rows
    else:
        lower = subscription.stamp(sms_paid_at - timedelta(minutes=30))
        upper = subscription.stamp(sms_paid_at + timedelta(minutes=5))
        candidates = db.execute("SELECT p.* FROM payments p WHERE p.phone=? AND ABS(p.amount * 100 - ?) < 0.5 AND p.status='success' AND p.verified=1 AND p.created_at BETWEEN ? AND ? ORDER BY p.id DESC LIMIT 4", (phone, amount_minor, lower, upper)).fetchall()
    matches = []
    matched_payments = []
    for candidate in candidates:
        if candidate["phone"] != phone or round(candidate["amount"] * 100) != amount_minor:
            continue
        # An exact M-Pesa receipt already linked to a successful, verified database
        # payment is authoritative for recovery. Older records without that receipt
        # still go through a fresh Paystack verification.
        if candidate["mpesa_reference"] and candidate["mpesa_reference"].upper() == receipt and candidate["status"] == "success" and candidate["verified"]:
            verified, error = candidate, None
        else:
            try:
                verified, error = verify_and_apply(candidate["reference"])
            except Exception as exc:
                current_app.logger.warning("Claim verification failed: %s", exc)
                continue
        if error or not verified or verified["status"] != "success" or not verified["verified"]:
            continue
        if verified["phone"] != phone or round(verified["amount"] * 100) != amount_minor:
            continue
        if verified["mpesa_reference"] and verified["mpesa_reference"].upper() != receipt:
            continue
        # The admin payment table displays created_at, so use that same recorded
        # time first and fall back to Paystack's paid_at for older records.
        use_gateway_time = not verified["created_at"]
        payment_time = verified["paid_at"] if use_gateway_time else verified["created_at"]
        if not payment_time:
            continue
        try:
            transaction_time = datetime.fromisoformat(payment_time.replace("Z", "+00:00"))
            if transaction_time.tzinfo is None:
                # Paystack's paid_at is UTC; legacy local timestamps may be stored
                # without an offset, so use the configured application timezone.
                zone = timezone.utc if use_gateway_time else ZoneInfo(current_app.config["TIMEZONE"])
                transaction_time = transaction_time.replace(tzinfo=zone)
            if abs((transaction_time.astimezone(timezone.utc) - sms_paid_at.astimezone(timezone.utc)).total_seconds()) > 600:
                continue
        except ValueError:
            continue
        matched_payments.append(verified)
        if not verified["subscription_id"]:
            continue
        match = db.execute("SELECT p.reference,p.package_name,p.amount,p.phone,s.expires_at,rc.code FROM payments p JOIN customers cu ON cu.id=p.customer_id JOIN subscriptions s ON s.id=p.subscription_id JOIN reconnection_codes rc ON rc.subscription_id=s.id WHERE p.id=? AND p.status='success' AND p.verified=1 AND cu.active=1 AND s.status='active' AND s.expires_at>? AND rc.status='active' AND rc.expires_at>?", (verified["id"], subscription.stamp(), subscription.stamp())).fetchone()
        if match:
            matches.append(match)
    if not matches and len(matched_payments) == 1:
        state = db.execute("SELECT cu.active customer_active,s.status subscription_status,s.expires_at,rc.code,rc.status code_status,rc.expires_at code_expires FROM payments p JOIN customers cu ON cu.id=p.customer_id LEFT JOIN subscriptions s ON s.id=p.subscription_id LEFT JOIN reconnection_codes rc ON rc.subscription_id=s.id WHERE p.id=?", (matched_payments[0]["id"],)).fetchone()
        if state and not state["customer_active"]:
            return jsonify(error="The payment receipt matches, but this customer account is suspended. Contact support to restore access."), 403
        if state and not state["subscription_status"]:
            return jsonify(error="The payment is verified, but it has no access pass attached yet. Contact support and provide M-Pesa receipt " + receipt + "."), 409
        if state and (state["subscription_status"] != "active" or state["expires_at"] <= subscription.stamp()):
            return jsonify(error="The receipt matches a verified payment, but its access pass has expired. Contact support if you believe the expiry is incorrect."), 410
        if state and (not state["code"] or state["code_status"] != "active" or state["code_expires"] <= subscription.stamp()):
            return jsonify(error="The receipt matches an active pass, but its reconnection code is no longer active. Contact support and provide M-Pesa receipt " + receipt + "."), 409
    if len(matches) != 1:
        return jsonify(error="We could not uniquely match and verify this payment. Check the phone number and paste the complete successful M-Pesa message."), 404
    match = matches[0]
    db.execute("INSERT INTO audit_logs(actor,action,detail,created_at) VALUES('customer','payment.claimed',?,?)", (match["reference"], subscription.stamp()))
    db.commit()
    return jsonify(ok=True, code=match["code"], phone=match["phone"], package_name=match["package_name"], amount=match["amount"], expires_at=match["expires_at"])


@bp.post("/api/reconnect")
def reconnect():
    body = request.get_json(silent=True) or {}
    code = str(body.get("code", ""))
    mac = str(body.get("mac", request.args.get("mac", ""))).upper()
    if not re.fullmatch(r"\d{8}", code):
        return jsonify(error="Enter the eight-digit reconnection code"), 400
    if not re.fullmatch(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}", mac):
        return jsonify(error="The Wi-Fi gateway did not provide a valid device address. Contact support."), 400
    db = connect()
    row = db.execute("SELECT c.*,s.status subscription_status,s.expires_at,s.max_devices,s.speed_mbps,cu.active customer_active FROM reconnection_codes c JOIN subscriptions s ON s.id=c.subscription_id JOIN customers cu ON cu.id=c.customer_id WHERE c.code=?", (code,)).fetchone()
    if not row or row["status"] != "active" or row["subscription_status"] != "active" or row["expires_at"] <= subscription.stamp() or not row["customer_active"]:
        return jsonify(error="This code is invalid or expired"), 403
    device = db.execute("SELECT * FROM devices WHERE mac=?", (mac,)).fetchone()
    if device and device["blocked"]:
        return jsonify(error="This device is blocked. Contact support."), 403
    if device and device["customer_id"] != row["customer_id"]:
        return jsonify(error="This device is associated with another customer"), 403
    count = db.execute("SELECT COUNT(*) FROM devices WHERE customer_id=?", (row["customer_id"],)).fetchone()[0]
    if not device and count >= row["max_devices"]:
        return jsonify(error="Device limit reached. Ask support to remove an old device."), 403
    try:
        adapter = get_network()
        settings = {item["key"]: item["value"] for item in db.execute("SELECT key,value FROM settings WHERE key IN ('allow_package_speed','auto_apply_network_settings','dns_primary','dns_secondary','family_safety_enabled','family_dns_primary','family_dns_secondary')").fetchall()}
        auto_apply = settings.get("auto_apply_network_settings", "1") == "1"
        family_safety = auto_apply and settings.get("family_safety_enabled", "0") == "1"
        dns_servers = None
        if auto_apply:
            dns_keys = ("family_dns_primary", "family_dns_secondary") if family_safety else ("dns_primary", "dns_secondary")
            dns_servers = [settings[key] for key in dns_keys if settings.get(key)]
        speed_mbps = row["speed_mbps"] if auto_apply and settings.get("allow_package_speed", "0") == "1" else None
        applied = adapter.authorize(mac, row["expires_at"], speed_mbps=speed_mbps, dns_servers=dns_servers, family_safety=family_safety, client_ip=request.remote_addr)
        client_ip = applied.get("client_ip") or request.remote_addr or ""
        if device:
            db.execute("UPDATE devices SET authorized=1,ip=?,last_seen=? WHERE id=?", (client_ip, subscription.stamp(), device["id"]))
            did = device["id"]
        else:
            did = db.execute("INSERT INTO devices(customer_id,mac,ip,authorized,last_seen) VALUES(?,?,?,1,?)", (row["customer_id"], mac, client_ip, subscription.stamp())).lastrowid
        db.execute("UPDATE reconnection_codes SET last_used_at=? WHERE id=?", (subscription.stamp(), row["id"]))
        db.execute("INSERT INTO network_sessions(device_id,subscription_id,ip,mac,started_at,status) VALUES(?,?,?,?,?,'active')", (did, row["subscription_id"], client_ip, mac, subscription.stamp()))
        db.commit()
        return jsonify(ok=True, message="Device authorized" )
    except Exception as exc:
        db.rollback()
        return jsonify(error=f"Network authorization failed: {exc}"), 503


@bp.post("/webhooks/paystack")
def webhook():
    from config import refresh_system_subscription_config
    refresh_system_subscription_config(current_app.config)
    raw = request.get_data(cache=True)
    signature = request.headers.get("Paystack-Signature", "")
    event = request.get_json(silent=True)
    valid_event = isinstance(event, dict)
    event = event if valid_event else {}
    data = event.get("data") or {}
    valid_transaction = isinstance(data, dict)
    data = data if valid_transaction else {}
    ref = str(data.get("reference", ""))
    system_payment = ref.startswith("SYS")
    if system_payment:
        secret = current_app.config["SYSTEM_SUBSCRIPTION_PAYSTACK_WEBHOOK_SECRET"] or current_app.config["SYSTEM_SUBSCRIPTION_PAYSTACK_SECRET_KEY"]
    else:
        package_secrets = {row["key"]: row["value"] for row in connect().execute("SELECT key,value FROM settings WHERE key IN ('package_paystack_secret_key','package_paystack_webhook_secret')").fetchall()}
        secret = package_secrets.get("package_paystack_webhook_secret") or current_app.config["PAYSTACK_WEBHOOK_SECRET"] or package_secrets.get("package_paystack_secret_key") or current_app.config["PAYSTACK_SECRET_KEY"]
    # Supports current versioned v1:key-id:hex format and legacy SHA-512 header.
    valid = False
    legacy = hmac.new(secret.encode(), raw, hashlib.sha512).hexdigest() if secret else ""
    valid = hmac.compare_digest(signature, legacy)
    if secret and not valid:
        import re
        expected = hmac.new(secret.encode(), raw, hashlib.sha512).hexdigest()
        for candidate in re.findall(r"v1=[^,:]+:([0-9a-fA-F]{128})", signature):
            valid |= hmac.compare_digest(candidate.lower(), expected)
    if not secret or not valid:
        return jsonify(error="Invalid webhook signature"), 401
    if not valid_event:
        return jsonify(error="Invalid webhook payload"), 400
    if not valid_transaction:
        return jsonify(error="Invalid webhook transaction"), 400
    if event.get("event") != "charge.success":
        return "", 200
    if not ref:
        return "", 200
    db = connect()
    event_key = ("system:" if system_payment else "internet:") + str(event.get("id") or ref)
    try:
        db.execute("INSERT INTO webhook_events(event_key,received_at) VALUES(?,?)", (event_key, subscription.stamp()))
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        return "", 200
    except sqlite3.Error:
        db.rollback()
        current_app.logger.exception("Unable to record Paystack webhook event")
        return jsonify(error="Webhook processing is temporarily unavailable"), 503
    try:
        if system_payment:
            from services.system_subscription import verify_payment
            status, message = verify_payment(db, ref, transaction=data)
            if status in ("failed", "cancelled", "abandoned", "expired"):
                return "", 200
            if status != "success":
                raise payment.PaystackError(message or "System subscription payment verification is pending", uncertain=True)
        else:
            applied, error = verify_and_apply(ref)
            if error or not applied or applied["status"] != "success":
                raise payment.PaystackError(error or "Customer payment verification is pending", uncertain=True)
    except Exception as exc:
        db.execute("DELETE FROM webhook_events WHERE event_key=?", (event_key,))
        db.commit()
        current_app.logger.exception("Webhook verification error: %s", exc)
        return jsonify(error="Verification pending"), 503
    return "", 200
