# Wi-Fi Subscription and Hotspot Management

A local customer portal and administration dashboard for selling time-based Wi-Fi passes. The web interface is built with Next.js, React, and shadcn/ui. A Flask API handles payments, subscriptions, recovery, and administration, with SQLite as the application database.

> **Integration status:** The payment workflow supports Paystack M-Pesa initiation and server-side verification. Live transactions and public webhook delivery must be configured and verified before accepting real payments. A MikroTik RouterOS v7 REST adapter is included, but it has only mocked tests and has not been accepted on physical router hardware. Do not use it to control paid access until the hardware acceptance checks below pass.

## Contents

- [Features](#features)
- [Architecture](#architecture)
- [Quick start on Windows](#quick-start-on-windows)
- [Manual development startup](#manual-development-startup)
- [Environment configuration](#environment-configuration)
- [Customer payment and recovery flow](#customer-payment-and-recovery-flow)
- [Admin dashboard](#admin-dashboard)
- [Administrator roles](#administrator-roles)
- [System subscription](#system-subscription)
- [Database, backups, and resets](#database-backups-and-resets)
- [API routes](#api-routes)
- [Deployment and network integration](#deployment-and-network-integration)
- [Troubleshooting](#troubleshooting)
- [Tests and maintenance](#tests-and-maintenance)

## Features

- Customer portal with active Wi-Fi packages, phone-number-only M-Pesa checkout, and access-code display.
- Paystack M-Pesa STK Push initiation and transaction verification by polling and webhook.
- Optional M-Pesa receipt recovery for successful payments, controlled by an admin setting.
- Customer reconnection using an access code and a gateway-provided device MAC address.
- Admin dashboard for overview analytics, customers, subscriptions, devices, payments, packages, and settings.
- Package creation and editing through one shared form, package archiving, and package status management.
- Admin system-subscription card with a separate developer Paystack account, M-Pesa prompt, payment status, and countdown.
- Unread admin notifications, with per-item mark-as-read and up to 10 newest unread notifications.
- Subscription expiry worker and a development utility to set the system-subscription countdown to zero or 30 days.
- SQLite database initialization and schema updates on Flask startup.

## Architecture

```text
Browser
  Next.js customer portal and admin dashboard (port 3001)
        | rewrites /api, /admin-api, /webhooks, /health
        v
  Flask API (port 5000 by default)
        |-- SQLite database (database/wifi.db by default)
        |-- Paystack API
        |-- Network adapter (mock by default)

Separate background process: expiry_worker.py
```

Main project areas:

| Path | Purpose |
| --- | --- |
| `app.py`, `config.py` | Flask app, configuration, health endpoint, and startup checks |
| `routes/customer.py` | Customer package, payment, claim/recovery, reconnect, and webhook routes |
| `routes/admin.py` | Admin session, dashboard data, package, customer, device, payment, settings, and system-subscription APIs |
| `services/payment.py` | Paystack HTTP calls and transaction verification helpers |
| `services/subscription.py` | Pass activation, expiry, and reconnection-code helpers |
| `services/system_subscription.py` | Developer system-subscription entitlement and payment verification |
| `services/network.py` | Mock adapter and RouterOS v7 REST adapter |
| `database.py` | SQLite schema, connections, and startup initialization |
| `models.py`, `repositories.py` | Typed records for the existing tables and the repository boundary for model reads/writes |
| `expiry_worker.py` | Periodic subscription-expiry worker |
| `frontend/app` | Next.js routes and shared layouts |
| `frontend/components/customer` | Customer portal components |
| `frontend/components/admin` | Admin dashboard, tables, analytics, settings, and subscription card |
| `frontend/components/ui` | Shared shadcn/ui components |
| `frontend/lib/api.js` | Browser API helpers |
| `frontend/styles` | Portal and admin styles, including responsive layouts |
| `tests` | Backend unit and payment-flow tests |

## Quick start on Windows

### Requirements

- Python 3 and `python.exe` on `PATH`.
- Node.js **20.9 or newer**, plus `npm.cmd` on `PATH`.
- Internet access on first launch to install dependencies and shadcn/ui source components.

From the project directory, run:

```powershell
.\run.bat
```

`run.bat` calls `run.ps1`. The launcher creates `.venv` if needed, installs Python dependencies when `requirements.txt` changes, installs frontend dependencies when dependency declarations or `package-lock.json` change, ensures the required shadcn/ui components exist, creates `.env` from `.env.example` if it is missing, then starts Flask, the expiry worker, and Next.js. Changing a frontend script or port alone does not reinstall npm packages.

Open:

- Customer portal: <http://localhost:3001/>
- Admin dashboard: <http://localhost:3001/admin>

The sample `.env.example` sets the first admin login to `admin` / `admin@123+`. Change these values before first startup and use a strong password. If `DEFAULT_ADMIN_PASSWORD` is blank, the app generates a one-time password and writes it to the Flask log. Admin credentials in `.env` are used only when the first admin account is created; changing them later does not change an existing account. Use **Settings → Administrator login** to update an existing login.

Keep the launcher window open while using the app. Press **Ctrl+C** to stop its services. Runtime logs are written to `logs/run/`; the rotating Flask application log is `logs/app.log`.

The frontend uses port `3001` by default, configurable with `FRONTEND_PORT`. The launcher can reuse an existing Wi-Fi app on that port; if another service owns it, stop that service or set `FRONTEND_PORT` to another free port. Flask uses `PORT` from the environment or `.env` and defaults to `5000`.

### Access from another device

Use the host computer's LAN address instead of `localhost`, for example `http://192.168.1.10:3001/`. Reserve that address in the router. Keep the admin route and management ports private from guest clients.

## Manual development startup

The Windows launcher is recommended because it starts all three processes and manages their logs. To run them separately, first install the dependencies and create `.env`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
Set-Location frontend
npm.cmd install
```

Then open three terminals in the project. Start one service in each terminal:

```powershell
# Flask API, from the project root
.\.venv\Scripts\python.exe app.py
```

```powershell
# Expiry worker, from the project root
.\.venv\Scripts\python.exe expiry_worker.py
```

```powershell
# Next.js frontend, from the frontend directory
$env:BACKEND_URL = "http://127.0.0.1:5000"
npm.cmd run dev
```

The expiry worker checks active Wi-Fi subscriptions and pending payment prompts every 5 seconds. An SQLite lease prevents simultaneous expiry sweeps; expired subscriptions stay active until device revocation succeeds. Failed router revocations are retried with exponential backoff (up to one hour), and active sessions are reconciled before expiry is recorded. A crashed worker's lease expires after 45 seconds. Payment prompts are marked failed after four minutes. If Flask is started manually, the worker must be started separately.

## Environment configuration

Copy `.env.example` to `.env` and edit it in the project root. Do not commit `.env` or put secret values in frontend code. The launcher creates it if it is absent.

### Application and database

| Variable | Purpose |
| --- | --- |
| `APP_NAME` | Application display name. |
| `APP_ENV` | Use `development` locally. Production mode enables additional startup checks. |
| `APP_SECRET_KEY` | Flask session signing key. Production requires a randomly generated value of at least 32 characters. |
| `PORT` | Flask listening port; defaults to `5000`. The launcher passes the selected port to the frontend API rewrites. |
| `FRONTEND_PORT` | Next.js listening port; defaults to `3001`. |
| `CUSTOMER_PORTAL_URL` | Public/base customer portal URL for server-rendered links; set it to the host and frontend port when accessed over a LAN or domain. |
| `DATABASE_PATH` | SQLite file path. Relative paths resolve from the project root; default is `database/wifi.db`. |
| `REPOSITORY_PROVIDER` | Model repository provider name. Defaults to `sqlite`; other providers must be implemented and registered before they can be selected. |
| `DATABASE_URL` | Connection URL reserved for a registered non-SQLite provider. It is not used by the current SQLite provider. |
| `TIMEZONE` | Time zone for local dates and subscription calculations; default is `Africa/Nairobi`. |
| `WIFI_NAME` | Default Wi-Fi name shown to customers. |
| `SUPPORT_PHONE` | Default support phone shown in the portal. |
| `SUPPORT_EMAIL` | Default shared email used for Paystack charges and support details. Customers do not need to enter an email address. Set a valid address before first initialization or update it under **Admin → Settings → Portal details**; an existing saved portal value takes precedence. |
| `DEFAULT_ADMIN_USERNAME` | Username for the first admin account only. |
| `DEFAULT_ADMIN_PASSWORD` | Password for the first admin account only. Set it before the first run. |

### Customer Wi-Fi payments

| Variable | Purpose |
| --- | --- |
| `PAYMENT_MODE` | `test` for Paystack test transactions; `live` requires an `sk_live_` secret key. |
| `PAYSTACK_SECRET_KEY` | Internet owner's Paystack secret key. Used only on the server. |
| `PAYSTACK_WEBHOOK_SECRET` | Signing secret for the internet payment webhook. |
| `PAYSTACK_BASE_URL` | Paystack API base URL; normally `https://api.paystack.co`. |

The customer flow charges the Wi-Fi/internet owner's Paystack account. Verification requires the exact payment reference, successful status, expected amount in minor units, and KES currency before a subscription is activated in an immediate SQLite transaction. Webhook event records are idempotent; transient processing failures remove the event marker so Paystack can retry. Keep these credentials separate from the system-subscription credentials below. The sample `.env.example` also contains `PAYSTACK_PUBLIC_KEY` and `APP_BASE_URL` for compatibility, but the current M-Pesa STK flow does not use them or send a Paystack key to the browser.

### Developer system-subscription payments

These settings belong to the developer's Paystack account and are separate from the internet owner's account:

| Variable | Purpose |
| --- | --- |
| `SYSTEM_SUBSCRIPTION_PAYSTACK_SECRET_KEY` | Secret key used to start and verify system-subscription payments. |
| `SYSTEM_SUBSCRIPTION_PAYSTACK_PUBLIC_KEY` | Public key configuration status for the system account. |
| `SYSTEM_SUBSCRIPTION_PAYSTACK_WEBHOOK_SECRET` | Webhook signing secret for the system account. |
| `SYSTEM_SUBSCRIPTION_AMOUNT` | System-subscription price in whole KES; defaults to `1000` and must be at least 1. |
| `SYSTEM_FREE_DAYS` | Free period after this installation's recorded start time. The code default is 14 days if omitted. The sample `.env.example` currently sets it to `0` for immediate-expiry development. |

System-subscription variables are re-read from the project `.env` when the relevant admin and payment APIs run, so edits to the credentials or amount do not require a Flask restart. Refresh the admin dashboard to request the updated amount/status. The system M-Pesa phone number is entered in the admin subscription card and stored in SQLite. The installation timestamp and paid-through date are also database state; the free-period length comes from `.env` and cannot be reset from the settings UI.

### Network adapter

| Variable | Purpose |
| --- | --- |
| `NETWORK_MODE` | `mock` for local development. Production rejects mock mode and requires a configured MikroTik router. |
| `ROUTER_CREDENTIAL_KEY` | Required random secret (at least 32 characters) used to encrypt the saved router password. Keep a stable backup; changing it makes existing ciphertext unreadable. |
| `ROUTER_CA_BUNDLE` | Optional CA bundle path for validating the router HTTPS certificate. System trust is used when omitted. |
| `ROUTER_HOST`, `ROUTER_PORT`, `ROUTER_USERNAME`, `ROUTER_PASSWORD` | Legacy `.env` placeholders. Configure connection details in admin Network Settings; the saved password is encrypted in SQLite. RouterOS HTTPS is required in production. |

Generate a key with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. RouterOS REST requires RouterOS v7.1beta4 or newer. Use HTTPS (`www-ssl`) with a trusted certificate; certificates are validated by default. `NETWORK_MODE=mikrotik` and production startup require saved router settings. Mock tests do not establish hardware compatibility or production readiness.

## Customer payment and recovery flow

1. The customer selects an active package and enters an M-Pesa phone number.
2. The server creates a payment record and requests an STK Push from Paystack. The customer approves it by entering their M-Pesa PIN on their phone. The prompt has a two-minute confirmation window.
3. The browser polls payment status; Paystack can also notify the server at the webhook route. Both paths verify the transaction with Paystack before marking it successful and creating a subscription.
4. The portal displays the access/reconnection code after successful verification.

An STK Push response means that the prompt was sent; it is not proof of payment. The system compares the Paystack reference, transaction status, KES amount, and currency. Webhook processing and polling are idempotent. Pending or unverified transactions do not create customer access. If a customer payment or system-subscription payment is still pending after two minutes from its recorded creation time, the backend marks it failed; the customer and admin payment screens also stop waiting after two minutes.

### Recover an access code

The **Automatic payment recovery** option in **Admin → Settings → Portal details** controls whether the claim form appears on the customer portal. If enabled, the customer submits the same phone number used to pay and the complete successful M-Pesa confirmation message (for example, one containing a receipt code, KES amount, date, and time).

The M-Pesa receipt/reference is checked first against successful, Paystack-verified payment records. Phone, amount, and transaction time are also validated. Older payments without a saved M-Pesa receipt use a narrower phone/amount/time search and are re-verified with Paystack. The claim flow does not trust an SMS alone or grant access to an unverified payment. The matching active customer pass and its code must still be valid.

## Admin dashboard

The Next.js admin interface is available at `/admin`. It has shared navigation and loads sections client-side rather than reloading the whole site. On mobile the sidebar opens as a floating drawer; only the content area scrolls.

| Section | Main actions and information |
| --- | --- |
| Overview | Customer, active-pass, revenue, and pending-payment cards; revenue/customer charts; weekly revenue-by-day-and-hour heatmap; recent transactions; CSV report download. |
| Customers | Search by phone/name, view pass and code details, suspend or reactivate accounts. |
| Subscriptions | Review active and expired passes, expiry, package snapshot, device limit, and reconnection code; manage eligible subscription actions. |
| Devices | Review known devices and use available block/unblock, disconnect, or remove actions. |
| Payments | Review payment references, phone, package, amount, provider, status, verification state, and dates. M-Pesa receipt numbers are shown where available. |
| Packages | Add packages in the form above the table; use **Edit** to load an existing package into that same form; archive packages that should no longer be sold. Editing a package does not rewrite the package snapshot on an existing payment or subscription. |
| Settings | Update portal details, automatic payment recovery, admin credentials, inspect integration status, manage system subscription, clear selected data tables, or reset business data. |

Admin API mutations require the signed-in session's CSRF token. Admin login attempts and selected customer/payment routes are rate limited.

### Notifications

The notification dropdown shows the 10 newest unread system/subscription updates. Use **Mark read** on an item to remove it from the unread list; read IDs are stored in the `settings` table. The unread badge count is based on the notifications currently returned by the API.

## System subscription

The system subscription pays the developer for this Wi-Fi software and is not the same charge as a customer's Wi-Fi package. Set the `SYSTEM_SUBSCRIPTION_PAYSTACK_*` keys to the developer account. The amount is controlled by `SYSTEM_SUBSCRIPTION_AMOUNT`; the admin enters the M-Pesa phone used to receive its STK prompt.

At installation, the database records `installed_at`. Free access lasts for `SYSTEM_FREE_DAYS` after that timestamp. Admins can pay before access expires; a successful system-subscription payment carries forward the later of the current paid-through date or free-trial expiry, then adds 30 days. For example, paying with 10 days of access remaining results in 40 days remaining. The admin dashboard displays the price, free/paid status, and countdown. When access expires, the admin navigation remains visible but content is locked behind the system payment card. Customer payment initiation returns a maintenance message while the system is locked.

The database cleanup/reset UI does not reset this timer. To set the system subscription timer for local development, run the helper from the project root:

```powershell
# Activate/extend the developer system subscription to 30 days from now
.\.venv\Scripts\python.exe .\reset_system_subscription.py 30

# Force system access to expire immediately, including any configured free period
.\.venv\Scripts\python.exe .\reset_system_subscription.py 0
```

The script updates only the `system_subscription` timer record. It does not clear customer Wi-Fi subscriptions, payment records, or system-payment history. This is a development utility; use it carefully with the configured database.

## Database, backups, and resets

SQLite is stored at `DATABASE_PATH` (default `database/wifi.db`). The schema is initialized when Flask starts. Important tables include:

- `packages`, `customers`, `subscriptions`, `payments`
- `devices`, `network_sessions`, `reconnection_codes`
- `settings`, `audit_logs`, `webhook_events`
- `system_subscription`, `system_subscription_payments`, `admins`

`models.py` mirrors the current table names and fields with typed Python records. It does not create tables or alter the database. `database.py` owns the SQLite schema, foreign-key enforcement, and the `schema_migrations` ledger; startup changes remain additive for existing installations. SQLite connections are request-scoped, enable foreign keys and a 15-second busy timeout, and use WAL mode. Use `database.transaction()` for atomic units of work; nested calls use savepoints and do not commit their caller's transaction. Catalog operations use `repositories.py`; its `Repository` interface separates those model operations from the SQLite implementation. SQLite remains the only implemented provider.

The database now has a default tenant, tenant memberships, tenant ownership columns, a tenant settings copy, and tenant-scoped repository checks. Existing records are assigned to the default tenant during startup migration. SQLite triggers reject cross-tenant customer, package, subscription, device, and session relationships. Tenant switching and tenant management are not enabled yet, and several existing administrative SQL queries and settings still use the legacy global tables; this application must still be treated as single-tenant until those routes and services are migrated and tenant-isolation tests cover them.

### Preparing a MySQL provider

MySQL is not a drop-in option yet. The current application still has SQLite-specific queries in payment, subscription, reporting, maintenance, startup, and worker code. The model/repository boundary is the starting point for a provider change; setting `REPOSITORY_PROVIDER=mysql` alone will fail until a MySQL provider is registered and the remaining direct SQLite call sites have been migrated.

To add MySQL while preserving the application’s logical data model:

1. Add a MySQL driver and implement a provider that satisfies the `Repository` protocol in `repositories.py`. It must support model lookup, filtered/sorted lists, create/update/delete, and transaction commit/rollback. Register it with `register_repository_provider("mysql", factory)`.
2. Create a versioned MySQL migration that maps the existing model fields and relationships to tables with the same names (`packages`, `private_offers`, `subscriptions`, `payments`, and the other tables listed above). Keep the current SQLite `SCHEMA` and migrations in place; do not point MySQL at or rewrite the SQLite file.
3. Move the remaining direct SQL operations in `app.py`, `routes/`, `services/`, `expiry_worker.py`, and `reset_system_subscription.py` behind repositories or portable query methods. Replace SQLite-only syntax such as `PRAGMA`, `INSERT OR IGNORE`, `ON CONFLICT`, `?` placeholders, and SQLite date functions with provider-neutral operations.
4. Add migration and behavior tests for both providers, including payment idempotency, subscription expiry, foreign-key behavior, reset ordering, and concurrent writes. Back up the SQLite database, migrate its rows with an explicit conversion script, and compare row counts and key relationships before changing production traffic.
5. After the MySQL provider and all call sites are migrated, configure `REPOSITORY_PROVIDER=mysql` and set `DATABASE_URL` to the provider’s connection string in the server environment. Keep credentials out of source control.

The SQLite provider remains the default and continues using `DATABASE_PATH` and the existing schema.

The admin **System reset and database cleanup** section can clear supported tables one at a time. Each action requires typing its confirmation phrase. **Reset system data** clears business data and saved portal settings, while preserving the signed-in administrator, system-subscription timer, system-subscription payment history, and `.env` configuration. Clearing the `settings` table individually also clears saved portal settings and notification read state; environment defaults are restored by the app as applicable.

Back up before destructive maintenance. Stop the app first or use SQLite's online backup API so a live WAL database is copied consistently:

Use the included helper for a verified online backup. Set `DATABASE_BACKUP_DIR` (default `database/backups`) to a persistent, access-controlled location; schedule the command with the host's task scheduler or cron. Keep copies off the application host and regularly test restore:

```powershell
python scripts/backup_database.py
python scripts/backup_database.py --restore database/backups/wifi-YYYYMMDDTHHMMSSZ.sqlite
```

Restore first creates a verified `.pre-restore-<UTC timestamp>` backup of the current database. Stop the Flask app and expiry worker before restoring. Protect backup files as production data: they contain customer, payment, administrator, and encrypted router credentials. Store `ROUTER_CREDENTIAL_KEY` separately and retain the same key to decrypt restored router credentials.

```python
import sqlite3

with sqlite3.connect("database/wifi.db") as source:
    with sqlite3.connect("wifi-backup.db") as destination:
        source.backup(destination)
```

Keep backups outside the web server's public directory and protect them like the live database.

## API routes

The browser talks to the Flask API through Next.js rewrites. Direct Flask paths are shown below.

| Route | Purpose |
| --- | --- |
| `GET /health` | Application, payment-key presence, configured network mode, and configured router connectivity. |
| `GET /api/packages` | List active customer packages. |
| `GET /api/portal` | Customer-facing portal settings, including whether recovery is enabled. |
| `POST /api/payments` | Start a customer M-Pesa payment; accepts `package_id` and `phone`. |
| `GET /api/payments/<reference>` | Check a payment and return verified pass details when available. |
| `POST /api/payments/claim` | Attempt recovery from a phone number and complete M-Pesa message; available only when enabled in settings. |
| `POST /api/reconnect` | Reconnect using an access code and gateway-provided device MAC. |
| `POST /webhooks/paystack` | Paystack `charge.success` webhook for customer and system payments. |
| `GET /admin/api/session` | Admin session/CSRF state. |
| `GET /admin/api/system-subscription` | System-subscription status, amount, and unread notifications. |
| `POST /admin/api/system-subscription/notifications/read` | Persist notification read state. |
| `POST /admin/api/system-subscription/charge` | Start the developer system-subscription M-Pesa prompt. |
| `GET /admin/api/system-subscription/payment/<reference>` | Poll and verify a developer system-subscription payment. |
| `POST /admin/api/system-subscription/reconcile` | Reconfirm a system payment from a pasted M-Pesa message; the receipt is checked against its phone, amount, time, and Paystack verification. |
| `/admin/api/<resource>` | Authenticated admin data and mutations; requires an admin session and CSRF token for writes. |

The browser uses `/admin-api/...` and Next.js rewrites it to Flask's `/admin/api/...`. It similarly rewrites `/api/...`, `/webhooks/...`, and `/health` to the backend configured by `BACKEND_URL`.

## Administrator roles

Admin routes now check the active tenant membership on every protected request and apply backend role permissions. Existing administrator accounts migrate as Network Owners. Finance Managers can read payment and expense data, manage expenses, and export reports; Customer Support can work with customers, subscriptions, and devices; Network Technicians can manage devices and read subscriptions. Network Owners and Administrators retain the current tenant administration access. Super Admin is reserved for future platform-level routes. User and tenant management screens, role assignment flows, and tenant-scoped SQL for the legacy administrative endpoints are not implemented yet, so the app is not ready to host multiple customer tenants.

## Deployment and network integration

### Paystack webhook

Paystack must be able to reach the webhook over public HTTPS. Configure the webhook URL as:

```text
https://<your-public-host>/webhooks/paystack
```

`localhost` and private `192.168.x.x` addresses are not reachable by Paystack. Use a properly configured HTTPS reverse proxy or managed tunnel for development/hosted deployments, and enter the matching webhook signing secret in `.env`. Keep the admin dashboard restricted by firewall, VPN, or another private access layer.

### Captive portal and router

For a real captive network, the gateway must redirect unauthenticated clients to the portal, allow pre-authentication access to the portal server, block WAN access until authorization, and prevent guest clients from reaching management interfaces. The integration must use a gateway-verified client MAC, not a MAC supplied by the customer.

Router captive portal and API behavior varies by model and firmware. The adapter uses RouterOS REST for hotspot IP bindings, active sessions, simple queues, and DNS. DNS settings apply at router level, not per subscriber. No router was available for acceptance testing. `MockNetwork` only simulates authorization in app memory and does not control internet access.

Before enabling paid access, test on the exact router model and firmware: TLS trust and API permissions; captive-portal redirect and pre-auth access; authorization and expiry; speed limits; block/unblock and active-session disconnect; reboot/reconnect behavior; router/API outage recovery; and interaction with manually managed bindings and queues. Verify that a bypassed binding grants only the intended device and that blocked bindings prevent WAN access. Mock tests do not replace hardware acceptance.

## Troubleshooting

| Symptom | Checks |
| --- | --- |
| `Port 3001 is already in use` | Stop another service using port 3001 or set `FRONTEND_PORT` to a free port. The launcher reuses a detected Wi-Fi app when possible, but it will not terminate an unrelated listener. Stop an older app with Ctrl+C in its launcher window. |
| `npm error ENOSPC` during startup | The launcher installs npm packages only when frontend dependencies or the lockfile changed. If an install is required, free disk space on the drive containing the npm cache (usually `%LOCALAPPDATA%\npm-cache`) and rerun `run.bat`. |
| `Startup failed: A service stopped` or startup timeout | Inspect `logs/run/flask.err.log`, `flask.out.log`, `next.err.log`, and `next.out.log`. Also check Node.js version and whether ports 3001/5000 are available. |
| Flask logs `NameError` or traceback during import | Read the first traceback line that names a project file; correct that Python import/decorator error before restarting. Logs from an earlier hot reload may refer to an older source revision. |
| Admin request returns 500 | Inspect `logs/app.log` and the Flask error log for the traceback and failing endpoint. |
| A system payment times out although M-Pesa confirmed it | The dashboard makes one final Paystack verification after its two-minute wait. If access was not credited, select **Dispute or reconfirm a payment**, enter the same M-Pesa phone number, and paste the complete confirmation text. The receipt is only accepted after Paystack, amount, phone, and time checks pass. |
| System subscription shows `Secret missing` or an old amount | Confirm the exact `SYSTEM_SUBSCRIPTION_PAYSTACK_SECRET_KEY` and `SYSTEM_SUBSCRIPTION_AMOUNT` names in the project-root `.env`, then refresh the admin page. System keys and amount are read from that file at runtime. Do not substitute the customer `PAYSTACK_SECRET_KEY`. System-subscription charges use the shared support email from Portal details, falling back to `SUPPORT_EMAIL`; they never use a customer's email. |
| M-Pesa prompt starts but payment stays pending | Confirm the phone number, Paystack account/mode, outbound server internet access, and webhook URL. Keep the payment page open for polling. A prompt alone is not a confirmed payment; pending payments fail after two minutes. |
| Paystack webhook never arrives locally | A public HTTPS URL is required. Localhost and LAN IP addresses cannot receive Paystack callbacks. |
| Customer cannot recover a code | Confirm Automatic payment recovery is enabled, the full successful M-Pesa message is provided, and phone/amount/time match a Paystack-verified payment. An expired or suspended pass needs admin support. |
| Customer sees system maintenance warning | The system subscription is in its free period only if configured, or has a verified paid entitlement. The developer system-subscription card must be paid after the free/paid access period expires. |
| Site starts but cannot enforce Wi-Fi access | The default network mode is a mock. This codebase has no tested router integration; connecting a real gateway requires implementation and hardware acceptance testing. |

The `/health` endpoint checks the configured router connection when RouterOS is enabled. It does not confirm captive-portal behavior or that Paystack can reach the webhook.

## Tests and maintenance

The backend test suite uses fake Paystack responses and the mock network adapter; it does not initiate live charges:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Frontend production compilation can be checked separately:

```powershell
Set-Location frontend
npm.cmd run build
```

These checks do not replace live Paystack acceptance, public webhook verification, captive-portal testing, or router hardware testing. To add a shadcn/ui component, run from `frontend`:

```powershell
npm.cmd exec -- shadcn add <component>
```

Generated component source is stored in `frontend/components/ui`.
