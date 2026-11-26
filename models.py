"""Typed records that mirror the existing SQLite tables.

These models describe application data only. They deliberately do not create,
rename, or migrate tables; database.py remains the owner of the SQLite schema.
"""
from dataclasses import asdict, dataclass, fields
from typing import ClassVar, TypeVar


@dataclass
class Model:
    __table__: ClassVar[str] = ""
    __pk__: ClassVar[str] = "id"

    @classmethod
    def from_record(cls, record):
        """Build a model from a sqlite Row, mapping, or a joined result row."""
        available = set(record.keys())
        values = {field.name: record[field.name] for field in fields(cls) if field.name in available}
        return cls(**values)

    def to_record(self, *, include_id=True):
        result = asdict(self)
        if not include_id:
            result.pop("id", None)
        return result


@dataclass
class Admin(Model):
    __table__: ClassVar[str] = "admins"
    username: str = ""
    password_hash: str = ""
    active: int = 1
    created_at: str = ""
    id: int | None = None


@dataclass
class Tenant(Model):
    __table__: ClassVar[str] = "tenants"
    slug: str = ""
    name: str = ""
    status: str = "active"
    created_at: str = ""
    id: int | None = None


@dataclass
class TenantMembership(Model):
    __table__: ClassVar[str] = "tenant_memberships"
    __pk__: ClassVar[str] = "id"
    tenant_id: int = 1
    admin_id: int = 0
    role: str = "administrator"
    active: int = 1
    created_at: str = ""
    id: int | None = None


@dataclass
class Customer(Model):
    __table__: ClassVar[str] = "customers"
    phone: str = ""
    full_name: str = ""
    active: int = 1
    created_at: str = ""
    tenant_id: int = 1
    id: int | None = None


@dataclass
class Package(Model):
    __table__: ClassVar[str] = "packages"
    name: str = ""
    description: str = ""
    price: float = 0
    duration_value: int = 1
    duration_unit: str = "days"
    max_devices: int = 1
    speed_mbps: int | None = None
    active: int = 1
    archived: int = 0
    created_at: str = ""
    tenant_id: int = 1
    id: int | None = None


@dataclass
class PrivateOffer(Model):
    __table__: ClassVar[str] = "private_offers"
    name: str = ""
    speed_mbps: int = 5
    monthly_price: float = 0
    description: str = ""
    active: int = 1
    created_at: str = ""
    tenant_id: int = 1
    id: int | None = None


@dataclass
class Subscription(Model):
    __table__: ClassVar[str] = "subscriptions"
    customer_id: int = 0
    package_id: int | None = None
    status: str = "pending"
    package_name: str = ""
    price: float = 0
    duration_value: int = 1
    duration_unit: str = "days"
    max_devices: int = 1
    speed_mbps: int | None = None
    starts_at: str = ""
    expires_at: str = ""
    created_at: str = ""
    manual: int = 0
    tenant_id: int = 1
    id: int | None = None


@dataclass
class Payment(Model):
    __table__: ClassVar[str] = "payments"
    customer_id: int = 0
    package_id: int = 0
    subscription_id: int | None = None
    amount: float = 0
    currency: str = "KES"
    phone: str = ""
    package_name: str = ""
    duration_value: int = 1
    duration_unit: str = "days"
    max_devices: int = 1
    speed_mbps: int | None = None
    provider: str = "paystack"
    method: str = "mpesa"
    reference: str = ""
    provider_reference: str = ""
    mpesa_reference: str = ""
    paid_at: str = ""
    status: str = "pending"
    verified: int = 0
    message: str = ""
    created_at: str = ""
    updated_at: str = ""
    tenant_id: int = 1
    id: int | None = None


@dataclass
class Device(Model):
    __table__: ClassVar[str] = "devices"
    customer_id: int | None = None
    mac: str | None = None
    ip: str = ""
    name: str = ""
    blocked: int = 0
    authorized: int = 0
    last_seen: str = ""
    tenant_id: int = 1
    id: int | None = None


@dataclass
class ReconnectionCode(Model):
    __table__: ClassVar[str] = "reconnection_codes"
    customer_id: int = 0
    subscription_id: int = 0
    code: str = ""
    status: str = "active"
    created_at: str = ""
    expires_at: str = ""
    last_used_at: str | None = None
    tenant_id: int = 1
    id: int | None = None


@dataclass
class NetworkSession(Model):
    __table__: ClassVar[str] = "network_sessions"
    device_id: int | None = None
    subscription_id: int | None = None
    router_session_id: str = ""
    ip: str = ""
    mac: str = ""
    started_at: str = ""
    ended_at: str | None = None
    status: str = "active"
    upload_bytes: int = 0
    download_bytes: int = 0
    tenant_id: int = 1
    id: int | None = None


@dataclass
class Setting(Model):
    __table__: ClassVar[str] = "settings"
    __pk__: ClassVar[str] = "key"
    key: str = ""
    value: str = ""


@dataclass
class AuditLog(Model):
    __table__: ClassVar[str] = "audit_logs"
    actor: str = ""
    action: str = ""
    detail: str = ""
    created_at: str = ""
    tenant_id: int = 1
    id: int | None = None


@dataclass
class WebhookEvent(Model):
    __table__: ClassVar[str] = "webhook_events"
    event_key: str = ""
    received_at: str = ""
    tenant_id: int = 1
    id: int | None = None


@dataclass
class SystemSubscription(Model):
    __table__: ClassVar[str] = "system_subscription"
    installed_at: str = ""
    paid_until: str = ""
    updated_at: str = ""
    id: int = 1


@dataclass
class SystemSubscriptionPayment(Model):
    __table__: ClassVar[str] = "system_subscription_payments"
    reference: str = ""
    provider_reference: str = ""
    mpesa_reference: str = ""
    phone: str = ""
    amount: float = 0
    status: str = "pending"
    message: str = ""
    paid_at: str = ""
    created_at: str = ""
    updated_at: str = ""
    id: int | None = None


@dataclass
class Expense(Model):
    __table__: ClassVar[str] = "expenses"
    expense_date: str = ""
    category: str = ""
    amount: float = 0
    notes: str = ""
    created_at: str = ""
    tenant_id: int = 1
    id: int | None = None


ModelType = TypeVar("ModelType", bound=Model)
