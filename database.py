"""SQLite schema and connection helpers."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime
import secrets
from zoneinfo import ZoneInfo
from flask import current_app, g

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS tenants(id INTEGER PRIMARY KEY, slug TEXT UNIQUE NOT NULL, name TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','suspended')), created_at TEXT NOT NULL);
INSERT OR IGNORE INTO tenants(id,slug,name,status,created_at) VALUES(1,'default','Default tenant','active',CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS admins(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tenant_memberships(id INTEGER PRIMARY KEY, tenant_id INTEGER NOT NULL REFERENCES tenants(id), admin_id INTEGER NOT NULL REFERENCES admins(id), role TEXT NOT NULL DEFAULT 'administrator', active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL, UNIQUE(tenant_id,admin_id));
CREATE TABLE IF NOT EXISTS customers(id INTEGER PRIMARY KEY, phone TEXT UNIQUE NOT NULL, full_name TEXT DEFAULT '', active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL, tenant_id INTEGER NOT NULL DEFAULT 1 REFERENCES tenants(id));
CREATE TABLE IF NOT EXISTS packages(id INTEGER PRIMARY KEY, name TEXT NOT NULL, description TEXT DEFAULT '', price REAL NOT NULL CHECK(price > 0), duration_value INTEGER NOT NULL CHECK(duration_value > 0), duration_unit TEXT NOT NULL CHECK(duration_unit IN ('minutes','hours','days','weeks','months')), max_devices INTEGER NOT NULL CHECK(max_devices > 0), speed_mbps INTEGER CHECK(speed_mbps IS NULL OR speed_mbps > 0), active INTEGER NOT NULL DEFAULT 1, archived INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, tenant_id INTEGER NOT NULL DEFAULT 1 REFERENCES tenants(id));
CREATE TABLE IF NOT EXISTS private_offers(id INTEGER PRIMARY KEY, name TEXT NOT NULL, speed_mbps INTEGER NOT NULL CHECK(speed_mbps > 0), monthly_price REAL NOT NULL CHECK(monthly_price > 0), description TEXT DEFAULT '', active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL, tenant_id INTEGER NOT NULL DEFAULT 1 REFERENCES tenants(id));
CREATE TABLE IF NOT EXISTS subscriptions(id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id), package_id INTEGER REFERENCES packages(id), status TEXT NOT NULL, package_name TEXT NOT NULL, price REAL NOT NULL, duration_value INTEGER NOT NULL, duration_unit TEXT NOT NULL, max_devices INTEGER NOT NULL, speed_mbps INTEGER, starts_at TEXT NOT NULL, expires_at TEXT NOT NULL, created_at TEXT NOT NULL, manual INTEGER NOT NULL DEFAULT 0, tenant_id INTEGER NOT NULL DEFAULT 1 REFERENCES tenants(id));
CREATE TABLE IF NOT EXISTS payments(id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id), package_id INTEGER NOT NULL REFERENCES packages(id), subscription_id INTEGER REFERENCES subscriptions(id), amount REAL NOT NULL, currency TEXT NOT NULL DEFAULT 'KES', phone TEXT NOT NULL, package_name TEXT NOT NULL, duration_value INTEGER NOT NULL, duration_unit TEXT NOT NULL, max_devices INTEGER NOT NULL, speed_mbps INTEGER, provider TEXT NOT NULL DEFAULT 'paystack', method TEXT NOT NULL DEFAULT 'mpesa', reference TEXT UNIQUE NOT NULL, provider_reference TEXT DEFAULT '', mpesa_reference TEXT DEFAULT '', paid_at TEXT DEFAULT '', status TEXT NOT NULL DEFAULT 'pending', verified INTEGER NOT NULL DEFAULT 0, message TEXT DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL, tenant_id INTEGER NOT NULL DEFAULT 1 REFERENCES tenants(id));
CREATE TABLE IF NOT EXISTS devices(id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES customers(id), mac TEXT UNIQUE, ip TEXT DEFAULT '', name TEXT DEFAULT '', blocked INTEGER NOT NULL DEFAULT 0, authorized INTEGER NOT NULL DEFAULT 0, last_seen TEXT NOT NULL, tenant_id INTEGER NOT NULL DEFAULT 1 REFERENCES tenants(id));
CREATE TABLE IF NOT EXISTS reconnection_codes(id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id), subscription_id INTEGER NOT NULL UNIQUE REFERENCES subscriptions(id), code TEXT UNIQUE NOT NULL, status TEXT NOT NULL DEFAULT 'active', created_at TEXT NOT NULL, expires_at TEXT NOT NULL, last_used_at TEXT, tenant_id INTEGER NOT NULL DEFAULT 1 REFERENCES tenants(id));
CREATE TABLE IF NOT EXISTS network_sessions(id INTEGER PRIMARY KEY, device_id INTEGER REFERENCES devices(id), subscription_id INTEGER REFERENCES subscriptions(id), router_session_id TEXT DEFAULT '', ip TEXT DEFAULT '', mac TEXT DEFAULT '', started_at TEXT NOT NULL, ended_at TEXT, status TEXT NOT NULL, upload_bytes INTEGER DEFAULT 0, download_bytes INTEGER DEFAULT 0, tenant_id INTEGER NOT NULL DEFAULT 1 REFERENCES tenants(id));
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tenant_settings(tenant_id INTEGER NOT NULL REFERENCES tenants(id), key TEXT NOT NULL, value TEXT NOT NULL, PRIMARY KEY(tenant_id,key));
CREATE TABLE IF NOT EXISTS schema_migrations(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS worker_leases(name TEXT PRIMARY KEY, owner TEXT NOT NULL, expires_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS network_operation_retries(device_id INTEGER PRIMARY KEY REFERENCES devices(id) ON DELETE CASCADE, attempts INTEGER NOT NULL DEFAULT 0, next_attempt_at TEXT NOT NULL, last_error TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS worker_leases(name TEXT PRIMARY KEY, owner TEXT NOT NULL, expires_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS network_operation_retries(device_id INTEGER PRIMARY KEY REFERENCES devices(id) ON DELETE CASCADE, attempts INTEGER NOT NULL DEFAULT 0, next_attempt_at TEXT NOT NULL, last_error TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit_logs(id INTEGER PRIMARY KEY, actor TEXT NOT NULL, action TEXT NOT NULL, detail TEXT DEFAULT '', created_at TEXT NOT NULL, tenant_id INTEGER NOT NULL DEFAULT 1 REFERENCES tenants(id));
CREATE TABLE IF NOT EXISTS webhook_events(id INTEGER PRIMARY KEY, event_key TEXT UNIQUE NOT NULL, received_at TEXT NOT NULL, tenant_id INTEGER NOT NULL DEFAULT 1 REFERENCES tenants(id));
CREATE TABLE IF NOT EXISTS system_subscription(id INTEGER PRIMARY KEY CHECK(id=1), installed_at TEXT NOT NULL, paid_until TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS system_subscription_payments(id INTEGER PRIMARY KEY, reference TEXT UNIQUE NOT NULL, provider_reference TEXT DEFAULT '', mpesa_reference TEXT DEFAULT '', phone TEXT NOT NULL, amount REAL NOT NULL, status TEXT NOT NULL DEFAULT 'pending', message TEXT DEFAULT '', paid_at TEXT DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS expenses(id INTEGER PRIMARY KEY, expense_date TEXT NOT NULL, category TEXT NOT NULL, amount REAL NOT NULL CHECK(amount > 0), notes TEXT DEFAULT '', created_at TEXT NOT NULL, tenant_id INTEGER NOT NULL DEFAULT 1 REFERENCES tenants(id));
CREATE INDEX IF NOT EXISTS idx_subscriptions_customer ON subscriptions(customer_id,status);
CREATE INDEX IF NOT EXISTS idx_subscriptions_expiry ON subscriptions(status,expires_at);
CREATE INDEX IF NOT EXISTS idx_payments_customer_status ON payments(customer_id,status,created_at);
CREATE INDEX IF NOT EXISTS idx_payments_subscription ON payments(subscription_id);
CREATE INDEX IF NOT EXISTS idx_devices_customer ON devices(customer_id);
CREATE INDEX IF NOT EXISTS idx_sessions_subscription_status ON network_sessions(subscription_id,status);
CREATE INDEX IF NOT EXISTS idx_sessions_device_status ON network_sessions(device_id,status);
CREATE INDEX IF NOT EXISTS idx_codes_customer_status ON reconnection_codes(customer_id,status);
CREATE INDEX IF NOT EXISTS idx_system_subscription_payments_reference ON system_subscription_payments(reference);
CREATE INDEX IF NOT EXISTS idx_expenses_date ON expenses(expense_date);
"""


def connect():
    if "db" not in g:
        path = current_app.config["DATABASE"]
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(path, timeout=15)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
        g.db.execute("PRAGMA busy_timeout=15000")
        g.db.execute("PRAGMA synchronous=NORMAL")
    return g.db


@contextmanager
def transaction(db, *, immediate=False):
    """Run an atomic unit of work, using a savepoint when nested.

    SQLite starts transactions implicitly for writes. Savepoints let a service
    compose repository operations without accidentally committing its caller's
    work, while an outer immediate transaction serializes read/modify/write
    flows such as payment activation.
    """
    nested = db.in_transaction
    savepoint = f"sp_{secrets.token_hex(8)}" if nested else None
    if nested:
        db.execute(f'SAVEPOINT "{savepoint}"')
    elif immediate:
        db.execute("BEGIN IMMEDIATE")
    try:
        yield db
    except BaseException:
        if nested:
            db.execute(f'ROLLBACK TO SAVEPOINT "{savepoint}"')
            db.execute(f'RELEASE SAVEPOINT "{savepoint}"')
        else:
            db.rollback()
        raise
    else:
        if nested:
            db.execute(f'RELEASE SAVEPOINT "{savepoint}"')
        else:
            db.commit()


def close_db(_error=None):
    repository = g.pop("repository", None)
    if repository is not None and hasattr(repository, "close"):
        repository.close()
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app):
    with app.app_context():
        db = connect()
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript(SCHEMA)
        payment_columns = {row["name"] for row in db.execute("PRAGMA table_info(payments)").fetchall()}
        for name in ("mpesa_reference", "paid_at"):
            if name not in payment_columns:
                db.execute(f"ALTER TABLE payments ADD COLUMN {name} TEXT DEFAULT ''")
        if "speed_mbps" not in payment_columns:
            db.execute("ALTER TABLE payments ADD COLUMN speed_mbps INTEGER")
        for table in ("packages", "subscriptions"):
            columns = {row["name"] for row in db.execute(f"PRAGMA table_info({table})").fetchall()}
            if "speed_mbps" not in columns:
                db.execute(f"ALTER TABLE {table} ADD COLUMN speed_mbps INTEGER")
        system_payment_columns = {row["name"] for row in db.execute("PRAGMA table_info(system_subscription_payments)").fetchall()}
        if "mpesa_reference" not in system_payment_columns:
            db.execute("ALTER TABLE system_subscription_payments ADD COLUMN mpesa_reference TEXT DEFAULT ''")
        db.execute("CREATE INDEX IF NOT EXISTS idx_payments_mpesa_reference ON payments(mpesa_reference)")
        db.execute("CREATE INDEX IF NOT EXISTS idx_payments_claim_match ON payments(phone,created_at)")
        now = datetime.now(ZoneInfo(app.config["TIMEZONE"])).isoformat(timespec="seconds")
        with transaction(db, immediate=True):
            db.execute("INSERT OR IGNORE INTO tenants(id,slug,name,status,created_at) VALUES(1,'default',?,'active',?)", (app.config["APP_NAME"], now))
            db.execute("UPDATE tenants SET name=? WHERE id=1 AND name='Default tenant'", (app.config["APP_NAME"],))
            tenant_tables = (
                "customers", "packages", "private_offers", "subscriptions", "payments", "devices",
                "reconnection_codes", "network_sessions", "audit_logs", "webhook_events", "expenses",
            )
            for table in tenant_tables:
                columns = {row["name"] for row in db.execute(f"PRAGMA table_info({table})").fetchall()}
                if "tenant_id" not in columns:
                    db.execute(f"ALTER TABLE {table} ADD COLUMN tenant_id INTEGER REFERENCES tenants(id)")
                db.execute(f"UPDATE {table} SET tenant_id=1 WHERE tenant_id IS NULL")
                db.execute(f"CREATE INDEX IF NOT EXISTS idx_{table}_tenant ON {table}(tenant_id)")
                db.execute(
                    f"CREATE TRIGGER IF NOT EXISTS trg_{table}_tenant_default AFTER INSERT ON {table} "
                    "WHEN NEW.tenant_id IS NULL BEGIN "
                    f"UPDATE {table} SET tenant_id=1 WHERE id=NEW.id; END"
                )
            tenant_relationships = {
                "subscriptions": ("customer_id", "customers", "package_id", "packages"),
                "payments": ("customer_id", "customers", "package_id", "packages", "subscription_id", "subscriptions"),
                "devices": ("customer_id", "customers"),
                "reconnection_codes": ("customer_id", "customers", "subscription_id", "subscriptions"),
                "network_sessions": ("device_id", "devices", "subscription_id", "subscriptions"),
            }
            for table, relationships in tenant_relationships.items():
                for child_key, parent_table in zip(relationships[::2], relationships[1::2]):
                    for operation in ("INSERT", "UPDATE"):
                        trigger = f"trg_{table}_tenant_{child_key}_{operation.lower()}"
                        db.execute(
                            f"CREATE TRIGGER IF NOT EXISTS {trigger} BEFORE {operation} ON {table} "
                            f"WHEN NEW.tenant_id IS NOT NULL AND NEW.{child_key} IS NOT NULL AND EXISTS("
                            f"SELECT 1 FROM {parent_table} parent WHERE parent.id=NEW.{child_key} AND parent.tenant_id<>NEW.tenant_id) "
                            "BEGIN SELECT RAISE(ABORT,'tenant relationship mismatch'); END"
                        )
            db.execute("INSERT OR IGNORE INTO tenant_settings(tenant_id,key,value) SELECT 1,key,value FROM settings")
            db.execute("INSERT OR IGNORE INTO tenant_memberships(tenant_id,admin_id,role,active,created_at) SELECT 1,id,'network_owner',active,created_at FROM admins")
            db.execute("INSERT OR IGNORE INTO schema_migrations(version,applied_at) VALUES(1,?)", (now,))
            db.execute("INSERT OR IGNORE INTO schema_migrations(version,applied_at) VALUES(2,?)", (now,))
            db.execute("INSERT OR IGNORE INTO schema_migrations(version,applied_at) VALUES(3,?)", (now,))
            db.execute("INSERT OR IGNORE INTO schema_migrations(version,applied_at) VALUES(4,?)", (now,))
        db.execute("INSERT OR IGNORE INTO system_subscription(id,installed_at,paid_until,updated_at) VALUES(1,?,'',?)", (now, now))
        db.commit()
    app.teardown_appcontext(close_db)
