"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import SystemSubscriptionCard from "./SystemSubscriptionCard";

const TABLES = [
  ["network_sessions", "Network sessions", "Clear before deleting devices."],
  ["reconnection_codes", "Reconnection codes", "Clear before deleting subscriptions."],
  ["payments", "Payments", "Clear before deleting customers or packages."],
  ["subscriptions", "Subscriptions", "Clear payments and codes first."],
  ["devices", "Devices", "Clear network sessions first."],
  ["customers", "Customers", "Clear payments, subscriptions, codes, and devices first."],
  ["packages", "Packages", "Clear payments and subscriptions first."],
  ["private_offers", "Private offers", "Monthly private internet offers."],
  ["webhook_events", "Webhook events", "Payment provider event history."],
  ["audit_logs", "Audit logs", "The cleanup action itself will be logged."],
  ["settings", "Settings", "Portal settings return to environment defaults."],
  ["system_subscription_payments", "System payment history", "Does not change the current subscription or free-period timer."],
  ["admins", "Other administrator accounts", "Your current signed-in account is preserved."],
];
const SETTINGS_TABS = [["portal", "Portal details"], ["account", "Admin account"], ["payments", "Package payments"], ["dns", "DNS configuration"], ["family-safety", "Family safety"], ["router", "Router setup"], ["billing", "System billing"], ["integrations", "Integrations"], ["maintenance", "Maintenance"]];

export default function SettingsPanel({ data, save, systemAccess, csrf, refreshSystemAccess, onToast }) {
  const values = data.values || {};
  const [pending, setPending] = useState(null);
  const [confirmation, setConfirmation] = useState("");
  const [activeTab, setActiveTab] = useState("portal");

  function prepare(operation, table = "") {
    setPending({ operation, table });
    setConfirmation("");
  }

  async function confirmMaintenance(event) {
    event.preventDefault();
    const phrase = pending.operation === "reset_all" ? "RESET ALL DATA" : `CLEAR ${pending.table}`;
    if (confirmation !== phrase) return;
    const completed = await save("maintenance", { operation: pending.operation, table: pending.table, confirmation }, "Database cleanup completed");
    if (completed) { setPending(null); setConfirmation(""); }
  }

  function savePortal(event) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    save("settings", {
      business_name: fields.get("business_name"),
      wifi_name: fields.get("wifi_name"),
      support_phone: fields.get("support_phone"),
      support_email: fields.get("support_email"),
      auto_resolve: fields.get("auto_resolve") ? "1" : "0",
    }, "Settings saved");
  }

  return (
    <div className="settings-workspace">
      <nav className="settings-tabs" role="tablist" aria-label="Settings sections">
        {SETTINGS_TABS.map(([key, label]) => <button type="button" role="tab" id={`settings-tab-${key}`} aria-selected={activeTab === key} aria-controls="settings-tab-panel" className={activeTab === key ? "active" : ""} key={key} onClick={() => setActiveTab(key)}>{label}</button>)}
      </nav>
      <div className="settings-tab-content" role="tabpanel" id="settings-tab-panel" aria-labelledby={`settings-tab-${activeTab}`}>
      {activeTab === "portal" && <section className="panel settings-panel">
        <div className="panel-heading"><div><h2>Portal details</h2><p>Business identity and customer payment recovery.</p></div><span className="settings-symbol">⌘</span></div>
        <form className="form-grid" onSubmit={savePortal}>
          {[["business_name", "Business name"], ["wifi_name", "Wi-Fi network name"], ["support_phone", "Support phone"], ["support_email", "Support email"]].map(([name, label]) => (
            <label key={name}>{label}<Input name={name} type={name === "support_email" ? "email" : "text"} defaultValue={values[name] || ""} required={name === "business_name" || name === "wifi_name"}/></label>
          ))}
          <label className="settings-auto-resolve"><Input type="checkbox" name="auto_resolve" defaultChecked={values.auto_resolve === "1"}/><span><strong>Automatic payment recovery</strong><small>Show customers a claim form to match an M-Pesa receipt with a payment already verified by Paystack.</small></span></label>
          <Button className="button button-primary">Save portal settings</Button>
        </form>
      </section>}

      {activeTab === "account" && <section className="panel settings-panel">
        <div className="panel-heading"><div><h2>Administrator login</h2><p>Update the username or set a new password for this account.</p></div><span className="settings-symbol">♙</span></div>
        <form className="form-grid" onSubmit={event => { event.preventDefault(); const fields = new FormData(event.currentTarget); save("credentials", Object.fromEntries(["username", "current_password", "new_password", "confirm_password"].map(key => [key, fields.get(key)])), "Admin login updated"); event.currentTarget.reset(); }}>
          <label>Username<Input name="username" defaultValue={data.username} maxLength="80" required/></label>
          <label>Current password<Input name="current_password" type="password" required/></label>
          <div className="settings-note">Leave the new password fields blank to keep your current password.</div>
          <label>New password<Input name="new_password" type="password" minLength="10"/></label>
          <label>Confirm new password<Input name="confirm_password" type="password" minLength="10"/></label>
          <Button className="button button-primary">Update admin login</Button>
        </form>
      </section>}

      {activeTab === "integrations" && <section className="panel settings-panel">
        <div className="panel-heading"><div><h2>Integrations &amp; service</h2><p>Current application configuration and connection status.</p></div><span className="settings-symbol">⌁</span></div>
        <div className="settings-list">
          <div><span>Payment provider</span><strong>Paystack M-Pesa · {data.payment_mode}</strong></div>
          <div><span>Secret key</span><strong className={`status-text ${data.paystack_configured ? "status-good" : "status-warn"}`}>{data.paystack_configured ? "Configured" : "Missing"}</strong></div>
          <div><span>Network mode</span><strong>{data.network_mode}{data.network_mode === "mock" ? " · development only" : ""}</strong></div>
          <div><span>Router integration</span><strong>{values.router_host ? `${values.router_mode || data.network_mode} · ${values.router_host}` : "Not configured"}</strong></div>
          <div><span>Timezone</span><strong>Africa/Nairobi</strong></div>
        </div>
        <p className="settings-hint">System subscription Paystack credentials remain in the server environment.</p>
      </section>}

      {activeTab === "dns" && <section className="panel settings-panel"><div className="panel-heading"><div><h2>DNS configuration</h2><p>Set DNS resolvers to apply to customer connections.</p></div><span className="settings-symbol">⌘</span></div><form className="form-grid" onSubmit={event => { event.preventDefault(); const fields = new FormData(event.currentTarget); save("settings", { dns_primary: fields.get("dns_primary"), dns_secondary: fields.get("dns_secondary") }, "DNS settings saved"); }}><label>Primary DNS server<input name="dns_primary" type="text" inputMode="decimal" defaultValue={values.dns_primary || "1.1.1.1"} required/></label><label>Secondary DNS server<input name="dns_secondary" type="text" inputMode="decimal" defaultValue={values.dns_secondary || "1.0.0.1"} required/></label><p className="settings-hint">Enter IPv4 or IPv6 resolver addresses. These settings apply automatically to new device connections when automatic network policies are enabled.</p><Button className="button button-primary">Save DNS settings</Button></form></section>}

      {activeTab === "family-safety" && <section className="panel settings-panel"><div className="panel-heading"><div><h2>Family safety</h2><p>Use family filtering DNS resolvers on connected devices.</p></div><span className="settings-symbol">⌂</span></div><form className="form-grid" onSubmit={event => { event.preventDefault(); const fields = new FormData(event.currentTarget); save("settings", { family_safety_enabled: fields.get("family_safety_enabled") ? "1" : "0", family_dns_primary: fields.get("family_dns_primary"), family_dns_secondary: fields.get("family_dns_secondary") }, "Family safety settings saved"); }}><label className="settings-auto-resolve"><input type="checkbox" name="family_safety_enabled" defaultChecked={values.family_safety_enabled === "1"}/><span><strong>Enable family safety DNS</strong><small>Use the family filtered resolvers for customer connections.</small></span></label><label>Family safe primary DNS<input name="family_dns_primary" type="text" inputMode="decimal" defaultValue={values.family_dns_primary || "1.1.1.3"} required/></label><label>Family safe secondary DNS<input name="family_dns_secondary" type="text" inputMode="decimal" defaultValue={values.family_dns_secondary || "1.0.0.3"} required/></label><p className="settings-hint">Defaults use Cloudflare’s family filtering resolvers. This setting takes effect automatically when network policies are enabled.</p><Button className="button button-primary">Save family safety settings</Button></form></section>}

      {activeTab === "payments" && <section className="panel settings-panel">
        <div className="panel-heading"><div><h2>Package payment credentials</h2><p>Credentials used when customers buy Wi-Fi packages.</p></div><span className="settings-symbol">$</span></div>
        <form className="form-grid" onSubmit={event => { event.preventDefault(); const fields = new FormData(event.currentTarget); save("settings", { package_paystack_secret_key: fields.get("package_paystack_secret_key"), package_paystack_public_key: fields.get("package_paystack_public_key"), package_paystack_webhook_secret: fields.get("package_paystack_webhook_secret") }, "Package payment settings saved"); event.currentTarget.reset(); }}>
          <div className="settings-list">
            <div><span>Secret key</span><strong className={`status-text ${data.package_paystack_configured ? "status-good" : "status-warn"}`}>{data.package_paystack_override ? "Settings override" : data.package_paystack_configured ? "Server environment fallback" : "Not configured"}</strong></div>
            <div><span>Public key</span><strong className={data.package_paystack_public_configured ? "status-good" : "status-warn"}>{data.package_paystack_public_override ? "Settings override" : data.package_paystack_public_configured ? "Server environment fallback" : "Not configured"}</strong></div>
            <div><span>System subscription keys</span><strong>Server environment only</strong></div>
          </div>
          <label>Paystack secret key<Input name="package_paystack_secret_key" type="password" autoComplete="new-password" placeholder={data.package_paystack_override ? "Saved · leave blank to keep" : data.paystack_configured ? "Using PAYSTACK_SECRET_KEY from environment" : "sk_test_…"}/></label>
          <label>Paystack public key<Input name="package_paystack_public_key" type="password" autoComplete="new-password" placeholder={data.package_paystack_public_override ? "Saved · leave blank to keep" : data.package_paystack_public_configured ? "Using PAYSTACK_PUBLIC_KEY from environment" : "pk_test_…"}/></label>
          <label>Paystack webhook secret<Input name="package_paystack_webhook_secret" type="password" autoComplete="new-password" placeholder={data.package_paystack_webhook_override ? "Saved · leave blank to keep" : "Using PAYSTACK_WEBHOOK_SECRET from environment"}/></label>
          <p className="settings-hint">Credentials are stored on this server and never shown again. Leave blank to keep saved values; without an override, each key falls back to its matching environment variable. System subscription keys remain in the environment.</p>
          <Button className="button button-primary">Save package payment settings</Button>
        </form>
      </section>}

      {activeTab === "router" && <section className="panel settings-panel"><div className="panel-heading"><div><h2>Router connection</h2><p>Connect this service to a MikroTik RouterOS v7 router.</p></div><span className="settings-symbol">⌁</span></div><form className="form-grid" onSubmit={event => { event.preventDefault(); const fields = new FormData(event.currentTarget); save("settings", { router_mode: fields.get("router_mode"), router_host: fields.get("router_host"), router_port: fields.get("router_port"), router_username: fields.get("router_username"), router_password: fields.get("router_password"), router_api_ssl: fields.get("router_api_ssl") ? "1" : "0" }, "Router settings saved"); event.currentTarget.reset(); }}><label>Router type<select name="router_mode" defaultValue={values.router_mode || "mikrotik"}><option value="mikrotik">MikroTik RouterOS v7</option></select></label><label>Router address<input name="router_host" defaultValue={values.router_host || ""} placeholder="192.168.88.1" required/></label><label>REST API port<input name="router_port" type="number" min="1" max="65535" defaultValue={values.router_port || "443"} required/></label><label>API username<input name="router_username" defaultValue={values.router_username || ""} autoComplete="username" required/></label><label>API password<input name="router_password" type="password" autoComplete="new-password" placeholder={data.router_password_configured ? "Saved · leave blank to keep" : "Router API password"}/></label><label className="settings-auto-resolve"><input type="checkbox" name="router_api_ssl" defaultChecked={values.router_api_ssl !== "0"}/><span><strong>Use HTTPS</strong><small>RouterOS must have its www-ssl REST service enabled.</small></span></label><p className="settings-hint">The app automatically applies device hotspot access, DNS, and package speed limits through the RouterOS REST API when a customer connects.</p><Button className="button button-primary">Save router settings</Button></form></section>}

      {activeTab === "billing" && <div className="system-settings-column"><SystemSubscriptionCard data={systemAccess} csrf={csrf} onRefresh={refreshSystemAccess} onToast={onToast}/></div>}

      {activeTab === "maintenance" && <section className="panel settings-panel maintenance-panel">
        <div className="panel-heading"><div><h2>System reset and database cleanup</h2><p>Remove selected table data, or clear all business data in one operation.</p></div><span className="settings-symbol">!</span></div>
        <div className="maintenance-warning"><strong>Permanent action</strong><span>Deleted records cannot be restored. The full reset preserves your current administrator account, system subscription timer, payment history, and environment configuration.</span></div>
        <div className="maintenance-table-list">
          {TABLES.map(([table, label, description]) => <div className="maintenance-table" key={table}>
            <div><strong>{label}</strong><small>{description}</small></div>
            <Button type="button" variant="outline" className="button button-danger-outline" onClick={() => prepare("clear_table", table)}>Clear table</Button>
          </div>)}
        </div>
        <div className="maintenance-reset-all"><div><strong>Reset all business data</strong><small>Clears payments, customers, subscriptions, packages, device sessions, webhooks, logs, and saved portal settings.</small></div><Button type="button" variant="destructive" className="button button-danger" onClick={() => prepare("reset_all")}>Reset system data</Button></div>
        {pending && <form className="maintenance-confirm" onSubmit={confirmMaintenance}>
          <label htmlFor="maintenance-confirmation">To confirm, type <code>{pending.operation === "reset_all" ? "RESET ALL DATA" : `CLEAR ${pending.table}`}</code></label>
          <Input id="maintenance-confirmation" value={confirmation} onChange={event => setConfirmation(event.target.value)} autoComplete="off" />
          <div><Button type="button" variant="secondary" className="button button-secondary" onClick={() => { setPending(null); setConfirmation(""); }}>Cancel</Button><Button type="submit" variant="destructive" className="button button-danger" disabled={confirmation !== (pending.operation === "reset_all" ? "RESET ALL DATA" : `CLEAR ${pending.table}`)}>Confirm deletion</Button></div>
        </form>}
      </section>}
      </div>
    </div>
  );
}
