"""Encryption helpers for credentials stored in tenant settings."""
import base64
import hashlib
import os


PREFIX = "enc:v1:"


def _fernet():
    from cryptography.fernet import Fernet
    from flask import current_app

    secret = str(current_app.config.get("ROUTER_CREDENTIAL_KEY") or os.getenv("ROUTER_CREDENTIAL_KEY", "")).strip()
    if len(secret) < 32:
        raise RuntimeError("Set ROUTER_CREDENTIAL_KEY to a randomly generated value of at least 32 characters")
    key = base64.urlsafe_b64encode(hashlib.sha256(secret.encode("utf-8")).digest())
    return Fernet(key)


def encrypt_router_secret(value):
    value = str(value or "")
    if not value:
        return ""
    if value.startswith(PREFIX):
        return value
    return PREFIX + _fernet().encrypt(value.encode("utf-8")).decode("ascii")


def decrypt_router_secret(value):
    value = str(value or "")
    if not value:
        return ""
    if not value.startswith(PREFIX):
        from flask import current_app
        if str(current_app.config.get("APP_ENV", "development")).lower() == "production":
            raise RuntimeError("A legacy plaintext router password is stored; configure ROUTER_CREDENTIAL_KEY and re-save the router settings")
        current_app.logger.warning("Legacy plaintext router password found; re-save router settings with ROUTER_CREDENTIAL_KEY to encrypt it")
        return value
    try:
        return _fernet().decrypt(value[len(PREFIX):].encode("ascii")).decode("utf-8")
    except Exception as exc:
        raise RuntimeError("Could not decrypt the stored router password; verify ROUTER_CREDENTIAL_KEY") from exc


def migrate_legacy_router_secret(db):
    row = db.execute("SELECT value FROM settings WHERE key='router_password'").fetchone()
    if not row or not row["value"] or row["value"].startswith(PREFIX):
        return False
    try:
        encrypted = encrypt_router_secret(row["value"])
    except RuntimeError:
        from flask import current_app
        if str(current_app.config.get("APP_ENV", "development")).lower() == "production":
            raise
        current_app.logger.warning("Router password remains plaintext until ROUTER_CREDENTIAL_KEY is configured")
        return False
    db.execute("UPDATE settings SET value=? WHERE key='router_password'", (encrypted,))
    db.commit()
    return True
