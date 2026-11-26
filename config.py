"""Environment-backed configuration for the Wi-Fi subscription service."""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

ROOT = Path(__file__).resolve().parent


def setting(key, default=""):
    return os.getenv(key, default).strip()


SYSTEM_SUBSCRIPTION_ENV = (
    "SYSTEM_SUBSCRIPTION_PAYSTACK_SECRET_KEY",
    "SYSTEM_SUBSCRIPTION_PAYSTACK_PUBLIC_KEY",
    "SYSTEM_SUBSCRIPTION_PAYSTACK_WEBHOOK_SECRET",
    "SYSTEM_SUBSCRIPTION_AMOUNT",
    "SYSTEM_FREE_DAYS",
)


def refresh_system_subscription_config(config):
    """Reload system billing configuration so .env edits don't need a restart."""
    try:
        from dotenv import dotenv_values
        values = dotenv_values(ROOT / ".env")
    except ImportError:
        values = {}

    for key in SYSTEM_SUBSCRIPTION_ENV:
        # A value explicitly present in the project .env takes precedence, including
        # an empty value; otherwise allow the process environment to supply it.
        value = values.get(key) if key in values else os.getenv(key)
        if key.endswith("_AMOUNT"):
            try:
                config[key] = max(1, int(str(value or "1000").strip()))
            except (TypeError, ValueError):
                config[key] = 1000
        elif key == "SYSTEM_FREE_DAYS":
            try:
                config[key] = max(0, int(str(value if value is not None else "14").strip()))
            except (TypeError, ValueError):
                config[key] = 14
        else:
            config[key] = str(value or "").strip()
    return config


class Config:
    APP_ENV = setting("APP_ENV", "development")
    SECRET_KEY = setting("APP_SECRET_KEY", "dev-only-change-me")
    DATABASE = (ROOT / setting("DATABASE_PATH", "database/wifi.db")).resolve()
    REPOSITORY_PROVIDER = setting("REPOSITORY_PROVIDER", "sqlite").lower()
    DATABASE_URL = setting("DATABASE_URL")
    PAYSTACK_SECRET_KEY = setting("PAYSTACK_SECRET_KEY")
    PAYSTACK_PUBLIC_KEY = setting("PAYSTACK_PUBLIC_KEY")
    SYSTEM_SUBSCRIPTION_PAYSTACK_SECRET_KEY = setting("SYSTEM_SUBSCRIPTION_PAYSTACK_SECRET_KEY")
    SYSTEM_SUBSCRIPTION_PAYSTACK_PUBLIC_KEY = setting("SYSTEM_SUBSCRIPTION_PAYSTACK_PUBLIC_KEY")
    SYSTEM_SUBSCRIPTION_PAYSTACK_WEBHOOK_SECRET = setting("SYSTEM_SUBSCRIPTION_PAYSTACK_WEBHOOK_SECRET")
    SYSTEM_SUBSCRIPTION_AMOUNT = int(setting("SYSTEM_SUBSCRIPTION_AMOUNT", "1000") or "1000")
    SYSTEM_FREE_DAYS = max(0, int(setting("SYSTEM_FREE_DAYS", "14") or "14"))
    PAYSTACK_WEBHOOK_SECRET = setting("PAYSTACK_WEBHOOK_SECRET")
    PAYSTACK_BASE_URL = setting("PAYSTACK_BASE_URL", "https://api.paystack.co").rstrip("/")
    PAYMENT_MODE = setting("PAYMENT_MODE", "test")
    NETWORK_MODE = setting("NETWORK_MODE", "mock")
    ROUTER_CREDENTIAL_KEY = setting("ROUTER_CREDENTIAL_KEY")
    ROUTER_CA_BUNDLE = setting("ROUTER_CA_BUNDLE")
    WIFI_NAME = setting("WIFI_NAME", "Community Wi-Fi")
    APP_NAME = setting("APP_NAME", "Wi-Fi Access")
    SUPPORT_PHONE = setting("SUPPORT_PHONE", "")
    SUPPORT_EMAIL = setting("SUPPORT_EMAIL", "")
    ADMIN_USERNAME = setting("DEFAULT_ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD = setting("DEFAULT_ADMIN_PASSWORD", "")
    PORTAL_URL = setting("CUSTOMER_PORTAL_URL", "http://127.0.0.1:5000")
    TIMEZONE = setting("TIMEZONE", "Africa/Nairobi")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = setting("APP_ENV") == "production"
    SESSION_COOKIE_SAMESITE = "Lax"
    MAX_CONTENT_LENGTH = 1024 * 1024
