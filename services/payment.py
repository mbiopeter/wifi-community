"""Paystack Charge and transaction verification client."""
from decimal import Decimal, InvalidOperation
import requests
from flask import current_app
from database import connect


class PaystackError(RuntimeError):
    def __init__(self, message, uncertain=False):
        super().__init__(message)
        self.uncertain = uncertain


def validate_transaction_reference(data, reference):
    """Reject malformed verification payloads and references for another charge."""
    if not isinstance(data, dict):
        raise PaystackError("Paystack returned an invalid transaction record", uncertain=True)
    if data.get("reference") != reference:
        raise PaystackError("Paystack reference mismatch")


def validate_successful_transaction(data, reference, expected_amount):
    """Validate Paystack's success state, reference, amount, and currency."""
    validate_transaction_reference(data, reference)
    if str(data.get("status", "")).lower() != "success":
        raise PaystackError("Paystack has not confirmed this transaction")
    try:
        amount = Decimal(str(data.get("amount")))
    except (InvalidOperation, TypeError, ValueError):
        raise PaystackError("Paystack returned an invalid transaction amount") from None
    if not amount.is_finite() or amount != Decimal(int(round(float(expected_amount) * 100))):
        raise PaystackError("Verified amount does not match this purchase")
    if str(data.get("currency", "")).upper() != "KES":
        raise PaystackError("Verified currency does not match this purchase")
    if data.get("customer") is not None and not isinstance(data["customer"], dict):
        raise PaystackError("Paystack returned an invalid customer record", uncertain=True)


def request(method, path, *, secret_key=None, **kwargs):
    if secret_key is None:
        row = connect().execute(
            "SELECT value FROM settings WHERE key='package_paystack_secret_key'"
        ).fetchone()
        key = (row["value"].strip() if row and row["value"] else "") or current_app.config["PAYSTACK_SECRET_KEY"]
    else:
        key = secret_key
    if not key:
        raise PaystackError("PAYSTACK_SECRET_KEY is not configured")
    try:
        response = requests.request(method, current_app.config["PAYSTACK_BASE_URL"] + path, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}, timeout=20, **kwargs)
        data = response.json()
    except requests.RequestException as exc:
        raise PaystackError("Could not confirm the request with Paystack", uncertain=True) from exc
    except ValueError as exc:
        raise PaystackError("Paystack returned an invalid response", uncertain=True) from exc
    if not response.ok or not data.get("status"):
        details = data.get("data") if isinstance(data.get("data"), dict) else {}
        message = (
            details.get("gateway_response")
            or details.get("message")
            or data.get("message")
            or "Paystack request failed"
        )
        if str(message).strip().lower() == "unable to process transaction":
            message = (
                "Paystack declined this payment attempt. Please wait 24 hours before "
                "retrying. If it still fails, contact Paystack support with the payment reference."
            )
        # Paystack can return a generic top-level message such as "Charge
        # attempted" when the HTTP response rejected the charge. Preserve the
        # HTTP status so the rejection can be diagnosed from the checkout.
        raise PaystackError(
            f"Paystack rejected the payment request (HTTP {response.status_code}): {message}",
            uncertain=response.status_code >= 500,
        )
    return data.get("data", {})


def charge(email, phone, amount, reference, metadata, *, secret_key=None):
    return request("POST", "/charge", secret_key=secret_key, json={"email": email, "amount": int(round(amount * 100)), "currency": "KES", "mobile_money": {"phone": phone, "provider": "mpesa"}, "reference": reference, "metadata": metadata})


def verify(reference, *, secret_key=None):
    from urllib.parse import quote
    return request("GET", f"/transaction/verify/{quote(str(reference), safe='')}", secret_key=secret_key)


def list_transactions(*, secret_key=None, **params):
    return request("GET", "/transaction", secret_key=secret_key, params=params)
