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
  ["webhook_events", "Webhook events", "Payment provider event history."],
  ["audit_logs", "Audit logs", "The cleanup action itself will be logged."],
  ["settings", "Settings", "Portal settings return to environment defaults."],
  ["system_subscription_payments", "System payment history", "Does not change the current subscription or free-period timer."],
  ["admins", "Other administrator accounts", "Your current signed-in account is preserved."],
];
const SETTINGS_TABS = [["portal", "Portal details"], ["account", "Admin account"], ["billing", "System billing"], ["integrations", "Integrations"], ["maintenance", "Maintenance"]];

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
          <div><span>Router integration</span><strong>Not configured</strong></div>
          <div><span>Timezone</span><strong>Africa/Nairobi</strong></div>
        </div>
        <p className="settings-hint">Payment credentials and router connection details are managed in the server environment.</p>
      </section>}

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
