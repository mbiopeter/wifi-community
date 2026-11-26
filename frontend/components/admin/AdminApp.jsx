"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ArrowDownToLine, ArrowRight, Bell, CircleDollarSign, CreditCard, LayoutDashboard, Laptop, LogOut, Menu, Package, Settings2, UsersRound, Clock3, Wifi, AlertTriangle, CheckCircle2, Info, X, Eye, EyeOff, LockKeyhole, UserRound, ReceiptText, CircleHelp } from "lucide-react";
import { adminApi, request } from "../../lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Bar, BarChart, CartesianGrid, Line, LineChart, Tooltip, XAxis, YAxis } from "recharts";
import { ChartContainer, ChartTooltipContent } from "@/components/ui/chart";
import DataTable from "./DataTable";
import DashboardAnalytics, { SectionSkeleton } from "./DashboardAnalytics";
import SettingsPanel from "./SettingsPanel";
import SystemSubscriptionCard from "./SystemSubscriptionCard";
import SystemPayments from "./SystemPayments";
import ReportExportDialog from "./ReportExportDialog";

const NAV = [["dashboard", "Overview", LayoutDashboard], ["analytics", "Analytics", CircleDollarSign], ["customers", "Customers", UsersRound], ["subscriptions", "Subscriptions", Clock3], ["vouchers", "Vouchers", ReceiptText], ["hotspot", "Hotspot sales", Wifi], ["payments", "Billing", CreditCard], ["system-payments", "System payments", ReceiptText], ["expenses", "Expenses", CircleDollarSign], ["packages", "Plans & pricing", Package], ["devices", "Devices", Laptop], ["monitoring", "Monitoring", Wifi], ["settings", "Settings", Settings2]];
const NAV_GROUPS = [["Workspace", NAV.filter(([key]) => ["dashboard", "analytics"].includes(key))], ["Customers", NAV.filter(([key]) => ["customers", "subscriptions"].includes(key))], ["Money", NAV.filter(([key]) => ["payments", "system-payments", "packages", "expenses"].includes(key))], ["Wi-Fi sales", NAV.filter(([key]) => ["hotspot", "vouchers"].includes(key))], ["Network", NAV.filter(([key]) => ["devices", "monitoring"].includes(key))], ["Manage", NAV.filter(([key]) => ["settings"].includes(key))]];
const UNITS = ["minutes", "hours", "days", "weeks", "months"];
const analyticsChartConfig = { revenue: { label: "Revenue", color: "#702bd1" }, customers: { label: "Paying customers", color: "#a477dc" }, transactions: { label: "Transactions", color: "#cfb6f0" } };
const money = value => `KES ${Number(value || 0).toLocaleString()}`;
const date = value => value ? new Date(value).toLocaleString() : "—";

export default function AdminApp() {
  const [session, setSession] = useState(null), [csrf, setCsrf] = useState(""), [pageData, setPageData] = useState(null), [systemAccess, setSystemAccess] = useState(null), [notificationsOpen, setNotificationsOpen] = useState(false), [mobileNavOpen, setMobileNavOpen] = useState(false), [error, setError] = useState(""), [toast, setToast] = useState(""), [toastTone, setToastTone] = useState("success"), [collapsed, setCollapsed] = useState(false);
  const [identity, setIdentity] = useState({ business_name: "Community Wi-Fi", wifi_name: "Wi-Fi network" });
  const [busy, setBusy] = useState(false);
  const pathname = usePathname();
  const notifyToast = useCallback((message, tone = "success") => { setToastTone(tone); setToast(message); }, []);
  const section = pathname?.split("/").filter(Boolean)[1] || "dashboard";
  const active = NAV.some(item => item[0] === section) ? section : "dashboard";
  const breadcrumbGroup = NAV_GROUPS.find(([, items]) => items.some(([key]) => key === active))?.[0] || "Workspace";
  const previousActive = useRef(active), pageContentRef = useRef(null), loadSequence = useRef(0), notificationWrapRef = useRef(null);

  const load = useCallback(async () => {
    const requestId = ++loadSequence.current;
    setError("");
    try {
      const sessionData = await request("/admin-api/session");
      if (requestId !== loadSequence.current) return;
      setSession(sessionData); setCsrf(sessionData.csrf);
      if (sessionData.authenticated) {
        const access = await adminApi("system-subscription");
        if (requestId !== loadSequence.current) return;
        setSystemAccess(access);
        if (access.locked) { setPageData(null); return; }
        const resource = ["dashboard", "analytics"].includes(active) ? "dashboard" : active === "system-payments" ? "system-subscription/payments" : active === "hotspot" ? "payments" : active;
        const data = await adminApi(resource);
        if (requestId !== loadSequence.current) return;
        setPageData(data);
        if (data?.values) setIdentity({ business_name: data.values.business_name || "Community Wi-Fi", wifi_name: data.values.wifi_name || "Wi-Fi network" });
      }
    } catch (e) { if (requestId === loadSequence.current) setError(e.message); }
  }, [active]);
  const refreshSystemAccess = useCallback(async () => {
    try {
      const access = await adminApi("system-subscription");
      setSystemAccess(access);
      if (!access.locked) await load();
    } catch (e) { setError(e.message); }
  }, [load]);
  useEffect(() => {
    if (!session?.authenticated) return;
    const timer = window.setInterval(refreshSystemAccess, 60000);
    return () => window.clearInterval(timer);
  }, [session?.authenticated, refreshSystemAccess]);
  useEffect(() => {
    if (!notificationsOpen) return;
    const closeOnOutside = event => { if (!notificationWrapRef.current?.contains(event.target)) setNotificationsOpen(false); };
    const closeOnEscape = event => { if (event.key === "Escape") setNotificationsOpen(false); };
    document.addEventListener("pointerdown", closeOnOutside);
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("pointerdown", closeOnOutside);
      document.removeEventListener("keydown", closeOnEscape);
    };
  }, [notificationsOpen]);
  useEffect(() => {
    if (!mobileNavOpen) return;
    const closeOnEscape = event => { if (event.key === "Escape") setMobileNavOpen(false); };
    document.addEventListener("keydown", closeOnEscape);
    return () => document.removeEventListener("keydown", closeOnEscape);
  }, [mobileNavOpen]);
  useEffect(() => {
    if (previousActive.current !== active) {
      previousActive.current = active;
      setMobileNavOpen(false);
      setPageData(null);
      pageContentRef.current?.scrollTo(0, 0);
    }
    load();
    return () => { loadSequence.current += 1; };
  }, [active, load]);
  useEffect(() => { setCollapsed(localStorage.getItem("admin-sidebar-collapsed") === "1"); }, []);
  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(() => setToast(""), 4200);
    return () => window.clearTimeout(timer);
  }, [toast]);
  useEffect(() => {
    if (!error || !session?.authenticated) return;
    setToastTone("error");
    setToast(error);
    setError("");
  }, [error, session?.authenticated]);

  async function save(resource, body, success = "Saved") {
    setBusy(true); setError("");
    try { await adminApi(resource, { method: "POST", csrf, body: JSON.stringify(body) }); setToastTone("success"); setToast(success); await load(); return true; }
    catch (e) { setError(e.message); return false; }
    finally { setBusy(false); }
  }
  async function action(resource, id, name, body = {}) { await save(`${resource}/${id}/${name}`, body, "Action completed"); }
  async function markNotificationRead(id) {
    try {
      await adminApi("system-subscription/notifications/read", { method: "POST", csrf, body: JSON.stringify({ ids: [id] }) });
      setSystemAccess(current => current ? { ...current, notifications: (current.notifications || []).filter(item => item.id !== id) } : current);
    } catch (e) { setError(e.message); }
  }
  async function login(event) { event.preventDefault(); const data = new FormData(event.currentTarget); setBusy(true); setError(""); try { const currentSession = await request("/admin-api/session", { credentials: "same-origin" }); const loginCsrf = currentSession.csrf || csrf; setCsrf(loginCsrf); await request("/admin-api/session", { method: "POST", credentials: "same-origin", csrf: loginCsrf, body: JSON.stringify({ username: data.get("username"), password: data.get("password"), csrf: loginCsrf }) }); location.assign("/admin"); } catch (e) { setError(e.message); } finally { setBusy(false); } }
  async function logout() { try { await request("/admin-api/session", { method: "DELETE", csrf }); setSession({ authenticated: false, csrf }); location.assign("/admin/login"); } catch (e) { setError(e.message); } }

  if (!session) return null;
  if (!session.authenticated) return <Login csrf={csrf} onSubmit={login} busy={busy} error={error} identity={identity} />;

  const heading = NAV.find(item => item[0] === active)?.[1] || "Overview";
  const notifications = systemAccess?.notifications || [];
  return <div className={`app-shell ${collapsed ? "is-collapsed" : ""} ${mobileNavOpen ? "mobile-nav-open" : ""}`} id="appShell">
    {mobileNavOpen&&<button type="button" className="sidebar-backdrop" aria-label="Close navigation" onClick={()=>setMobileNavOpen(false)}/>}
    <aside className={`sidebar ${mobileNavOpen?"mobile-open":""}`}><Link className="brand" href="/admin"><span className="brand-mark">{identity.business_name?.trim()?.charAt(0)?.toUpperCase() || "W"}</span><span className="brand-copy"><strong>{identity.business_name}</strong><small>CONTROL CENTER</small></span></Link><nav className="main-nav">{NAV_GROUPS.map(([group, items]) => <div className="nav-group" key={group}><div className="nav-caption">{group}</div>{items.map(([key, label, Icon]) => <Link className={`nav-link ${active === key ? "active" : ""}`} href={key === "dashboard" ? "/admin" : `/admin/${key}`} key={key} title={label}><span className="nav-icon"><Icon size={17}/></span><span className="nav-text">{label}</span></Link>)}</div>)}</nav><div className="sidebar-bottom"><div className="workspace-card"><span className="status-pulse"/><span className="workspace-copy"><strong>{identity.wifi_name}</strong><small>Workspace online</small></span></div><Button variant="ghost" className="signout" onClick={logout}><LogOut size={17}/><span className="nav-text">Sign out</span></Button></div></aside>
    <main className="main-area">
      <header className="topbar"><div className="topbar-left"><Button variant="ghost" size="icon" className="icon-button sidebar-toggle" aria-label={mobileNavOpen?"Close navigation":"Open navigation"} aria-expanded={mobileNavOpen} onClick={()=>{if(window.matchMedia("(max-width: 760px)").matches)setMobileNavOpen(open=>!open);else{const value=!collapsed;setCollapsed(value);localStorage.setItem("admin-sidebar-collapsed",value?"1":"0");}}}><Menu size={18}/></Button><div className="crumb"><span>{breadcrumbGroup}</span><b>›</b><strong>{heading}</strong></div></div>
        <div className="topbar-right"><Link className="topbar-help" href="/admin/settings" title="Help and settings" aria-label="Help and settings"><CircleHelp size={17}/></Link><div className="notification-wrap" ref={notificationWrapRef}><Button variant="ghost" size="icon" className="notification-trigger" aria-label={`Unread system notifications${notifications.length ? ` (${notifications.length})` : ""}`} aria-expanded={notificationsOpen} onClick={() => { setNotificationsOpen(open => !open); refreshSystemAccess(); }}><Bell size={18}/>{notifications.length > 0 && <span className="notification-count">{notifications.length}</span>}</Button>{notificationsOpen && <section className="notification-popover" role="dialog" aria-label="Unread system notifications"><div className="notification-popover-head"><div><strong>Unread notifications</strong><small>Showing the 10 newest unread updates</small></div><Button variant="ghost" size="icon" className="notification-close" aria-label="Close notifications" onClick={() => setNotificationsOpen(false)}><X size={15}/></Button></div>{notifications.length ? <div className="notification-list">{notifications.map((item,index) => { const Icon = item.type === "error" ? AlertTriangle : item.type === "success" ? CheckCircle2 : Info; return <article className={`notification-item ${item.type}`} key={`${item.id||item.title||"notification"}-${index}`}><Icon size={17}/><div className="notification-copy"><strong>{item.title}</strong><p>{item.message}</p><small className="notification-time">{item.created_at ? date(item.created_at) : ""}</small></div><button className="notification-mark-read" type="button" aria-label={`Mark ${item.title} as read`} onClick={() => markNotificationRead(item.id)}>Mark read</button></article>; })}</div> : <div className="notification-empty">You’re all caught up.</div>}</section>}</div><span className="avatar">{identity.business_name.slice(0, 1).toUpperCase()}</span></div>
      </header>
      <div className="page-content" ref={pageContentRef}>{!systemAccess?.locked && <div className="page-heading"><div><div className="eyebrow">ADMINISTRATION</div><h1>{heading}</h1><p className="page-subtitle">{({dashboard:"Monitor performance and manage your Wi-Fi business.",analytics:"Review sales, customer activity and access trends.",vouchers:"Find and manage customer access codes.",hotspot:"Review customer hotspot pass sales.",monitoring:"Review connected device sessions recorded by the network.",expenses:"Record operating costs and review spend over time."})[active] || `Manage your ${heading.toLowerCase()} workspace.`}</p></div>{["dashboard","payments","hotspot"].includes(active) && <ReportExportDialog endpoint="/admin-api/reports/payments.csv" title="Export payment report" trigger={<Button variant="outline" className="button button-light"><ArrowDownToLine size={15}/> Download report</Button>}/>}</div>}
        {systemAccess?.locked ? <SystemSubscriptionCard data={systemAccess} csrf={csrf} onRefresh={refreshSystemAccess} onToast={notifyToast} locked/> : renderSection(active, pageData, save, action, busy, systemAccess, refreshSystemAccess, csrf, notifyToast)}
      </div>
      <footer className="page-footer"><span>Wi-Fi Admin</span><span>Management console</span></footer>
      <div className="toast-region" aria-live="polite" aria-atomic="true">{toast && <div className={`toast-item ${toastTone}`} role={toastTone === "error" ? "alert" : "status"}>{toastTone === "error" ? <AlertTriangle size={17}/> : <CheckCircle2 size={17}/>}<span>{toast}</span><button type="button" aria-label="Dismiss notification" onClick={() => setToast("")}><X size={15}/></button></div>}</div>
    </main>
  </div>;
}

function Login({ csrf, onSubmit, busy, error, identity }) {
  const [passwordVisible, setPasswordVisible] = useState(false);
  return <main className="login-page"><Card className="panel login-card">
    <div className="login-brand"><span className="brand-mark">{identity.business_name?.trim()?.charAt(0)?.toUpperCase() || "W"}</span><span><strong>{identity.business_name || "Wi-Fi Access"}</strong><small>ADMINISTRATOR CONSOLE</small></span></div>
    <div className="eyebrow">SECURE WORKSPACE</div><h1>Welcome back</h1><p>Sign in to manage your network and customer access.</p>
    {error && <div className="notice error" role="alert">{error}</div>}
    <form className="form-grid" onSubmit={onSubmit}>
      <input type="hidden" name="csrf" value={csrf}/>
      <Label htmlFor="admin-username" className="login-field"><span className="login-field-label"><UserRound size={15}/> Username</span><Input id="admin-username" name="username" autoComplete="username" placeholder="Enter your username" required/></Label>
      <div className="login-field-group"><Label htmlFor="admin-password" className="login-field"><span className="login-field-label"><LockKeyhole size={15}/> Password</span></Label><span className="login-password-control"><Input id="admin-password" type={passwordVisible ? "text" : "password"} name="password" autoComplete="current-password" placeholder="Enter your password" required/><button type="button" className="password-toggle" aria-label={passwordVisible ? "Hide password" : "Show password"} aria-pressed={passwordVisible} onClick={() => setPasswordVisible(value => !value)}>{passwordVisible ? <EyeOff size={16}/> : <Eye size={16}/>}</button></span></div>
      <Button className="button button-primary login-submit" disabled={busy}>{busy ? <><span className="login-spinner"/>Signing in…</> : <>Sign in <ArrowRight className="login-submit-arrow" size={16}/></>}</Button>
    </form>
    <footer className="login-footer"><span>© {new Date().getFullYear()} {identity.business_name || "Community Wi-Fi"}</span><span>Version 1.0.0</span></footer>
  </Card></main>;
}

function renderSection(active, data, save, action, busy, systemAccess, refreshSystemAccess, csrf, onToast) {
  if (!data) return <SectionSkeleton section={active}/>;
  if (active === "system-payments") return <SystemPayments data={data}/>;
  if (active === "analytics") return <AnalyticsSection data={data}/>;
  if (active === "vouchers") return <VouchersSection rows={data} action={action} onToast={onToast}/>;
  if (active === "monitoring") return <MonitoringSection rows={data}/>;
  if (active === "expenses") return <ExpensesSection rows={data} save={save} action={action} busy={busy}/>;
  if (active === "dashboard") {
    const stats = data.stats || {};
    const metrics = [["Total customers", "customers", "blue", UsersRound], ["Active passes", "active", "green", Wifi], ["Revenue today", "today", "violet", CircleDollarSign], ["Pending payments", "pending", "amber", Clock3]];
    const accessLabel = systemAccess?.status === "active" ? "Active" : systemAccess?.status === "trial" ? "Trial" : systemAccess?.status || "Checking";
    const remainingDays = systemAccess?.days_remaining;
    return <><section className="dashboard-welcome"><div className="dashboard-welcome-copy"><span className="dashboard-overline">BUSINESS OVERVIEW</span><h2>Your network at a glance</h2><p>Track customer access, collections and subscription activity from one place.</p></div><div className="dashboard-welcome-tools"><span className={`plan-status-pill ${systemAccess?.status === "active" ? "is-active" : ""}`}><i/>{accessLabel}{remainingDays !== null && remainingDays !== undefined && Number.isFinite(Number(remainingDays)) ? <small>{remainingDays} days left</small> : null}</span><Link className="dashboard-quick-link primary" href="/admin/system-payments"><ReceiptText size={15}/> Billing history <ArrowRight size={14}/></Link></div></section><section className="kpi-grid">{metrics.map(([label, key, tone, Icon]) => <Card className="kpi-card" key={key}><div className="kpi-top"><span className="kpi-label">{label}</span><span className={`kpi-icon ${tone}`}><Icon size={16} strokeWidth={2}/></span></div><strong>{key === "today" ? money(stats[key]) : stats[key]}</strong><div className="kpi-foot"><span className="kpi-hint">{key === "today" ? "Successful transactions" : key === "customers" ? "Registered accounts" : key === "active" ? "Currently in service" : "Awaiting confirmation"}</span></div></Card>)}</section><DashboardAnalytics daily={data.daily || []} heatmap={data.revenue_heatmap || []} passMix={data.pass_mix || []}/><section className="secondary-stats"><div><span>All-time revenue</span><strong>{money(stats.revenue)}</strong></div><div><span>Expired passes</span><strong>{stats.expired}</strong></div><div><span>Authorized devices</span><strong>{stats.devices}</strong></div></section><section className="panel table-panel"><div className="panel-heading"><div><h2>Recent transactions</h2><p>The latest customer payments</p></div><Link className="inline-link" href="/admin/payments">View transactions <ArrowRight size={13}/></Link></div><DataTable columns={[{label:"Reference",value:r=>r.mpesa_reference || r.reference},{label:"Customer",value:r=>r.phone},{label:"Amount",value:r=>money(r.amount)},{label:"Status",render:r=><Badge variant="outline" className={`badge ${r.status}`}>{r.status}</Badge>,value:r=>r.status},{label:"Date",value:r=>date(r.created_at)}]} rows={data.recent||[]} empty="No payments recorded yet."/></section></>;
  }
  if (active === "packages") return <PackagesSection data={data} save={save} action={action} busy={busy}/>;
  if (active === "customers") return <section className="panel"><DataTable columns={[{label:"Phone",value:r=>r.phone},{label:"Name",value:r=>r.full_name||"—"},{label:"Subscriptions",value:r=>r.subscriptions},{label:"Code",value:r=>r.code||"—"},{label:"Status",value:r=>r.active?"Active":"Suspended"},{label:"Action",render:r=><button className="text-btn" onClick={()=>action("customers",r.id,"toggle")}>{r.active?"Suspend":"Reactivate"}</button>,value:()=>"Manage"}]} rows={data} empty="No customers found."/></section>;
  if (["payments", "hotspot"].includes(active)) return <section className="panel"><div className="panel-head"><h2>{active === "hotspot" ? "Hotspot pass sales" : "Transactions"}</h2><span>Most recent 500</span></div><DataTable columns={[{label:"Reference",value:r=>r.mpesa_reference || r.reference},{label:"Customer",value:r=>r.phone},{label:"Package",value:r=>r.package_name||"—"},{label:"Amount",value:r=>money(r.amount)},{label:"Method",value:r=>`${r.provider} · ${r.method}`},{label:"Status",render:r=><Badge variant="outline" className={`badge ${r.status}`}>{r.status}</Badge>,value:r=>r.status},{label:"Verified",value:r=>r.verified?"Yes":"No"},{label:"Date",value:r=>date(r.created_at)}]} rows={data}/></section>;
  if (active === "devices") return <section className="panel"><DataTable columns={[{label:"MAC address",value:r=>r.mac},{label:"Customer",value:r=>r.phone||"—"},{label:"IP",value:r=>r.ip||"—"},{label:"Last seen",value:r=>date(r.last_seen)},{label:"Connection",value:r=>r.blocked?"Blocked":r.authorized?"Authorized":"Disconnected"},{label:"Action",render:r=><div className="action-stack"><button className="text-btn" onClick={()=>action("devices",r.id,r.blocked?"unblock":"block")}>{r.blocked?"Unblock":"Block"}</button><button className="text-btn" onClick={()=>action("devices",r.id,"disconnect")}>Disconnect</button><button className="text-btn" onClick={()=>confirm("Remove this device?")&&action("devices",r.id,"remove")}>Remove</button></div>,value:()=>"Manage"}]} rows={data} empty="No associated devices."/></section>;
  if (active === "subscriptions") return <><section className="panel"><DataTable columns={[{label:"Customer",value:r=>r.phone},{label:"Package snapshot",value:r=>`${r.package_name} · ${money(r.price)}${r.manual?" · Manual activation":""}`},{label:"Status",value:r=>r.status},{label:"Start",value:r=>date(r.starts_at)},{label:"Expiry",value:r=>date(r.expires_at)},{label:"Devices",value:r=>r.max_devices},{label:"Reconnect code",value:r=>r.code||"—"},{label:"Actions",render:r=><SubscriptionActions row={r} action={action}/>,value:()=>"Manage"}]} rows={data.subscriptions||[]} empty="No subscriptions yet."/></section></>;
  if (active === "settings") return <SettingsPanel data={data} save={save} systemAccess={systemAccess} csrf={csrf} refreshSystemAccess={refreshSystemAccess} onToast={onToast}/>;
  return null;
}

function AnalyticsSection({data}) {
  const stats = data.stats || {};
  const days = data.daily || [];
  const weeklyRevenue = days.reduce((total, day) => total + Number(day.revenue || 0), 0);
  const weeklyTransactions = days.reduce((total, day) => total + Number(day.transactions || 0), 0);
  const average = weeklyTransactions ? weeklyRevenue / weeklyTransactions : 0;
  const chartDays = days.map(day => ({ ...day, label: new Date(`${day.day}T12:00:00`).toLocaleDateString(undefined, { weekday: "short", day: "numeric" }), revenue: Number(day.revenue || 0), transactions: Number(day.transactions || 0), customers: Number(day.customers || 0) }));
  const subscriptionMix = data.pass_mix || [];
  return <div className="capability-workspace analytics-workspace"><section className="capability-metrics"><Card><span>Revenue · 7 days</span><strong>{money(weeklyRevenue)}</strong></Card><Card><span>Transactions · 7 days</span><strong>{weeklyTransactions}</strong></Card><Card><span>Average payment</span><strong>{money(average)}</strong></Card><Card><span>Active passes</span><strong>{stats.active || 0}</strong></Card></section><section className="analytics-chart-grid"><Card className="panel analytics-focus-card"><div className="panel-heading"><div><h2>Revenue performance</h2><p>Successful customer payments, by day</p></div><span className="analytics-range">LAST 7 DAYS</span></div><ChartContainer config={analyticsChartConfig} className="analytics-deep-chart"><BarChart accessibilityLayer data={chartDays} margin={{top:8,right:10,bottom:0,left:0}}><CartesianGrid vertical={false} stroke="#ece8f2" strokeDasharray="3 4"/><XAxis dataKey="label" axisLine={false} tickLine={false} tickMargin={9}/><YAxis axisLine={false} tickLine={false} width={48} tickFormatter={value=>value>=1000?`${(value/1000).toFixed(1)}k`:value}/><Tooltip content={<ChartTooltipContent labelFormatter={label=>label} formatter={value=>[money(value),"Revenue"]}/>}/><Bar dataKey="revenue" fill="var(--color-revenue)" radius={[5,5,0,0]} maxBarSize={38}/></BarChart></ChartContainer></Card><Card className="panel analytics-focus-card"><div className="panel-heading"><div><h2>Customer activity</h2><p>Paying customers and completed transactions</p></div></div><div className="analytics-legend"><span><i className="analytics-customer-dot"/>Customers</span><span><i className="analytics-transaction-dot"/>Transactions</span></div><ChartContainer config={analyticsChartConfig} className="analytics-deep-chart"><LineChart accessibilityLayer data={chartDays} margin={{top:8,right:10,bottom:0,left:0}}><CartesianGrid vertical={false} stroke="#ece8f2" strokeDasharray="3 4"/><XAxis dataKey="label" axisLine={false} tickLine={false} tickMargin={9}/><YAxis axisLine={false} tickLine={false} allowDecimals={false} width={32}/><Tooltip content={<ChartTooltipContent labelFormatter={label=>label}/>}/><Line type="monotone" dataKey="customers" stroke="var(--color-customers)" strokeWidth={2.5} dot={{r:3,fill:"var(--color-customers)"}} activeDot={{r:5}}/><Line type="monotone" dataKey="transactions" stroke="var(--color-transactions)" strokeWidth={2.5} dot={{r:3,fill:"var(--color-transactions)"}} activeDot={{r:5}}/></LineChart></ChartContainer></Card></section><section className="panel analytics-status-panel"><div><h2>Subscription health</h2><p>Current customer pass status</p></div><div className="analytics-status-list">{subscriptionMix.length?subscriptionMix.map(item=><span key={item.status}><b>{item.total}</b>{item.status}</span>):<span>No subscription activity recorded yet.</span>}</div></section><section className="panel table-panel"><div className="panel-heading"><div><h2>Daily performance</h2><p>Customer and revenue totals for the last seven days.</p></div></div><DataTable columns={[{label:"Date",value:r=>new Date(`${r.day}T12:00:00`).toLocaleDateString()},{label:"Revenue",render:r=><strong>{money(r.revenue)}</strong>,value:r=>r.revenue},{label:"Customers",value:r=>r.customers},{label:"Transactions",value:r=>r.transactions}]} rows={days} empty="No daily activity yet."/></section></div>;
}

function VouchersSection({rows,action,onToast}) {
  const records = Array.isArray(rows) ? rows : Array.isArray(rows?.vouchers) ? rows.vouchers : Array.isArray(rows?.rows) ? rows.rows : Array.isArray(rows?.data) ? rows.data : [];
  const active = records.filter(row=>row.code_status === "active" && row.subscription_status === "active").length;
  async function copyCode(code) { try { await navigator.clipboard.writeText(code); onToast("Access code copied"); } catch { onToast("Could not copy access code", "error"); } }
  return <div className="capability-workspace"><section className="capability-metrics"><Card><span>Access codes</span><strong>{records.length}</strong></Card><Card><span>Active</span><strong>{active}</strong></Card><Card><span>Expired or revoked</span><strong>{records.length-active}</strong></Card><Card><span>Unique customers</span><strong>{new Set(records.map(row=>row.phone)).size}</strong></Card></section><section className="panel table-panel"><div className="panel-heading"><div><h2>Customer access codes</h2><p>Codes are issued with a subscription and follow its expiry or revocation status.</p></div></div><DataTable columns={[{label:"Access code",render:r=><strong className="voucher-code">{r.code}</strong>,value:r=>r.code},{label:"Customer",value:r=>r.phone},{label:"Package",value:r=>r.package_name},{label:"Price",render:r=>money(r.price),value:r=>r.price},{label:"Code status",render:r=><Badge variant="outline" className={`badge ${r.code_status}`}>{r.code_status}</Badge>,value:r=>r.code_status},{label:"Expires",value:r=>date(r.expires_at)},{label:"Actions",render:r=><div className="package-actions"><Button type="button" variant="outline" size="sm" onClick={()=>copyCode(r.code)}>Copy</Button>{r.subscription_status==="active"&&<Button type="button" variant="ghost" size="sm" onClick={()=>confirm(`Revoke access for ${r.phone}?`)&&action("subscriptions",r.subscription_id,"revoke")}>Revoke</Button>}</div>,value:r=>`${r.subscription_status} manage`}]} rows={records} empty="Access codes appear here after a subscription is issued."/></section></div>;
}

function MonitoringSection({rows}) {
  const records = Array.isArray(rows) ? rows : Array.isArray(rows?.sessions) ? rows.sessions : Array.isArray(rows?.rows) ? rows.rows : Array.isArray(rows?.data) ? rows.data : [];
  const active = records.filter(row=>row.status === "active").length;
  const bytes = records.filter(row=>row.status === "active").reduce((total,row)=>total+Number(row.upload_bytes||0)+Number(row.download_bytes||0),0);
  const formatBytes = value => value < 1024*1024 ? `${(value/1024).toFixed(1)} KB` : value < 1024*1024*1024 ? `${(value/(1024*1024)).toFixed(1)} MB` : `${(value/(1024*1024*1024)).toFixed(2)} GB`;
  return <div className="capability-workspace"><section className="capability-metrics"><Card><span>Active sessions</span><strong>{active}</strong></Card><Card><span>Tracked sessions</span><strong>{records.length}</strong></Card><Card><span>Active transfer</span><strong>{formatBytes(bytes)}</strong></Card><Card><span>Network mode</span><strong>Session log</strong></Card></section><section className="panel table-panel"><div className="panel-heading"><div><h2>Network sessions</h2><p>Sessions recorded by customer connections and admin device actions.</p></div></div><DataTable columns={[{label:"Customer",value:r=>r.phone||"—"},{label:"Device",value:r=>r.mac||"—"},{label:"IP address",value:r=>r.ip||"—"},{label:"Package",value:r=>r.package_name||"—"},{label:"Started",value:r=>date(r.started_at)},{label:"Ended",value:r=>r.ended_at?date(r.ended_at):"—"},{label:"Transfer",value:r=>formatBytes(Number(r.upload_bytes||0)+Number(r.download_bytes||0))},{label:"Status",render:r=><Badge variant="outline" className={`badge ${r.status}`}>{r.status}</Badge>,value:r=>r.status}]} rows={records} empty="No network sessions have been recorded yet."/></section></div>;
}

function ExpensesSection({rows,save,action,busy}) {
  const records = Array.isArray(rows) ? rows : Array.isArray(rows?.expenses) ? rows.expenses : Array.isArray(rows?.rows) ? rows.rows : Array.isArray(rows?.data) ? rows.data : [];
  const today = new Date();
  const todayString = `${today.getFullYear()}-${String(today.getMonth()+1).padStart(2,"0")}-${String(today.getDate()).padStart(2,"0")}`;
  const month = todayString.slice(0,7);
  const monthTotal = records.filter(row=>String(row.expense_date).startsWith(month)).reduce((sum,row)=>sum+Number(row.amount||0),0);
  async function submit(event) { event.preventDefault(); const form=event.currentTarget; const body=Object.fromEntries(new FormData(form)); if(await save("expenses",body,"Expense recorded")) form.reset(); }
  return <div className="capability-workspace"><section className="capability-metrics"><Card><span>Total recorded</span><strong>{money(records.reduce((sum,row)=>sum+Number(row.amount||0),0))}</strong></Card><Card><span>This month</span><strong>{money(monthTotal)}</strong></Card><Card><span>Expense entries</span><strong>{records.length}</strong></Card><Card><span>Categories</span><strong>{new Set(records.map(row=>row.category)).size}</strong></Card></section><section className="panel expense-entry-panel"><div className="panel-heading"><div><h2>Record an expense</h2><p>Track operating costs alongside your customer revenue.</p></div></div><form className="expense-entry-form" onSubmit={submit}><label>Date<input name="expense_date" type="date" defaultValue={todayString} max={todayString} required/></label><label>Category<select name="category" defaultValue="Connectivity" required>{["Connectivity","Equipment","Rent","Utilities","Maintenance","Staff","Marketing","Other"].map(value=><option key={value}>{value}</option>)}</select></label><label>Amount in KES<input name="amount" type="number" min="0.01" step="0.01" placeholder="0.00" required/></label><label className="expense-notes">Notes<input name="notes" maxLength="500" placeholder="Optional details"/></label><Button type="submit" disabled={busy}><CircleDollarSign size={15}/> Add expense</Button></form></section><section className="panel table-panel"><div className="panel-heading"><div><h2>Expense history</h2><p>Recorded costs, newest first.</p></div><ReportExportDialog endpoint="/admin-api/reports/expenses.csv" title="Export expense report" trigger={<Button variant="outline" className="button button-light"><ArrowDownToLine size={14}/> Export report</Button>}/></div><DataTable columns={[{label:"Date",value:r=>r.expense_date},{label:"Category",value:r=>r.category},{label:"Amount",render:r=><strong>{money(r.amount)}</strong>,value:r=>r.amount},{label:"Notes",value:r=>r.notes||"—"},{label:"Action",render:r=><Button type="button" variant="ghost" size="sm" className="expense-delete" onClick={()=>confirm("Delete this expense entry?")&&action("expenses",r.id,"delete")}>Delete</Button>,value:()=>"Delete entry"}]} rows={records} empty="No expenses recorded yet."/></section></div>;
}

function PackagesSection({data,save,action,busy}) {
  const [tab,setTab]=useState("packages");
  const [editing,setEditing]=useState(null);
  const [includeSpeed,setIncludeSpeed]=useState(false);
  const packages=Array.isArray(data)?data:(data.packages||[]);
  const allowSpeed=Boolean(data.allow_package_speed);
  const maxSpeed=Number(data.max_speed_mbps||100);
  async function submit(event) {
    event.preventDefault();
    const values=Object.fromEntries(new FormData(event.currentTarget));
    const result=await save("packages",{...(editing?{id:editing.id}:{}),...values,active:values.active==="1"},editing?"Package updated":"Package added");
    if(result){setEditing(null);setIncludeSpeed(false);}
  }
  return <div className="packages-workspace">
    <nav className="settings-tabs" role="tablist" aria-label="Package management"><button type="button" role="tab" aria-selected={tab==="packages"} className={tab==="packages"?"active":""} onClick={()=>setTab("packages")}>Packages</button><button type="button" role="tab" aria-selected={tab==="offers"} className={tab==="offers"?"active":""} onClick={()=>setTab("offers")}>Offers</button></nav>
    {tab==="offers"?<OffersSection offers={data.offers||[]} save={save} action={action} busy={busy}/>:<>
    <section className="panel package-form-panel"><div className="panel-heading"><div><span className="eyebrow">PACKAGE CATALOG</span><h2>{editing?`Edit ${editing.name}`:"Add a package"}</h2><p>{editing?"Update the package details and save your changes.":"Set the price, duration, and device limit customers can purchase."}</p></div>{editing&&<Button type="button" variant="outline" onClick={()=>{setEditing(null);setIncludeSpeed(false);}}>Cancel edit</Button>}</div>
      <form key={editing?.id||"new-package"} className="form-grid package-form" onSubmit={submit}>
        <label>Package name<input name="name" defaultValue={editing?.name||""} required/></label><label>Price in KES<input name="price" type="number" min="1" step="1" defaultValue={editing?.price||""} required/></label><label>Duration<input name="duration_value" type="number" min="1" defaultValue={editing?.duration_value||""} required/></label><label>Duration unit<select name="duration_unit" defaultValue={editing?.duration_unit||"days"}>{UNITS.map(unit=><option key={unit}>{unit}</option>)}</select></label><label>Maximum devices<input name="max_devices" type="number" min="1" defaultValue={editing?.max_devices||1} required/></label>{allowSpeed&&<><label className="settings-auto-resolve"><input type="checkbox" name="include_speed_limit" checked={includeSpeed} onChange={event=>setIncludeSpeed(event.target.checked)}/><span><strong>Set a speed limit</strong><small>Cap this package’s upload and download speed.</small></span></label>{includeSpeed&&<label>Speed limit (Mbps)<input name="speed_mbps" type="number" min="1" max={maxSpeed} step="1" defaultValue={editing?.speed_mbps||""} placeholder={`Up to ${maxSpeed} Mbps`} required/><small>Maximum available: {maxSpeed} Mbps.</small></label>}</>}<label>Description<input name="description" defaultValue={editing?.description||""}/></label><label>Status<select name="active" defaultValue={editing?editing.active?"1":"0":"1"}><option value="1">Active</option><option value="0">Inactive</option></select></label>
        <div className="package-form-actions"><Button type="submit" disabled={busy}>{editing?"Save changes":"Add package"}</Button></div>
      </form>
    </section>
    <section className="panel package-table-panel"><div className="panel-heading"><div><h2>Packages</h2><p>Manage the plans available in your customer portal.</p></div><Badge variant="outline">{packages.length} total</Badge></div>
      <DataTable columns={[{label:"Package",render:r=><div className="package-name-cell"><strong>{r.name}</strong><small>{r.description||"No description"}</small></div>,value:r=>`${r.name} ${r.description||""}`},{label:"Price",render:r=><strong>{money(r.price)}</strong>,value:r=>money(r.price)},{label:"Duration",value:r=>`${r.duration_value} ${r.duration_unit}`},{label:"Speed",value:r=>allowSpeed&&r.speed_mbps?`${r.speed_mbps} Mbps`:"Default"},{label:"Devices",value:r=>`${r.max_devices} max`},{label:"Subscriptions",value:r=>r.subscriptions},{label:"Status",render:r=><Badge variant="outline" className={`badge ${r.active?"success":"muted"}`}>{r.active?"Active":"Inactive"}</Badge>,value:r=>r.active?"Active":"Inactive"},{label:"Actions",render:r=><div className="package-actions"><Button type="button" variant="outline" size="sm" onClick={()=>{setEditing(r);setIncludeSpeed(Boolean(r.speed_mbps));document.querySelector(".package-form-panel")?.scrollIntoView({behavior:"smooth",block:"start"});}}>Edit</Button><Button type="button" variant="ghost" size="sm" onClick={()=>confirm(`Archive ${r.name}?`)&&action("packages",r.id,"archive")}>Archive</Button></div>,value:()=>"Edit or archive"}]} rows={packages} empty="Add your first package using the form above."/>
    </section>
    </>}
  </div>;
}
function OffersSection({offers,save,action,busy}) {
  const [editing,setEditing]=useState(null);
  async function submit(event) { event.preventDefault(); const values=Object.fromEntries(new FormData(event.currentTarget)); const ok=await save("offers",{...(editing?{id:editing.id}:{}),...values,active:values.active==="1"},editing?"Offer updated":"Offer created"); if(ok)setEditing(null); }
  return <div className="packages-workspace"><section className="panel package-form-panel"><div className="panel-heading"><div><span className="eyebrow">PRIVATE INTERNET</span><h2>{editing?`Edit ${editing.name}`:"Add a monthly offer"}</h2><p>Set a monthly price for a private connection speed. Private offers have no device limit.</p></div>{editing&&<Button type="button" variant="outline" onClick={()=>setEditing(null)}>Cancel edit</Button>}</div><form key={editing?.id||"new-offer"} className="form-grid package-form" onSubmit={submit}><label>Offer name<input name="name" defaultValue={editing?.name||""} required/></label><label>Internet speed (Mbps)<input name="speed_mbps" type="number" min="1" step="1" list="private-offer-speeds" defaultValue={editing?.speed_mbps||5} required/><datalist id="private-offer-speeds">{[5,10,20,50,100,200,500,1000].map(speed=><option key={speed} value={speed}/>)}</datalist></label><label>Monthly price in KES<input name="monthly_price" type="number" min="1" step="1" defaultValue={editing?.monthly_price||""} required/></label><label>Description<input name="description" defaultValue={editing?.description||""}/></label><label>Status<select name="active" defaultValue={editing?editing.active?"1":"0":"1"}><option value="1">Active</option><option value="0">Inactive</option></select></label><div className="package-form-actions"><Button type="submit" disabled={busy}>{editing?"Save changes":"Add offer"}</Button></div></form></section><section className="panel package-table-panel"><div className="panel-heading"><div><h2>Private offers</h2><p>Monthly subscriptions for private internet connections.</p></div><Badge variant="outline">{offers.length} total</Badge></div><DataTable columns={[{label:"Offer",render:r=><div className="package-name-cell"><strong>{r.name}</strong><small>{r.description||"No description"}</small></div>,value:r=>`${r.name} ${r.description||""}`},{label:"Speed",value:r=>`${r.speed_mbps} Mbps`},{label:"Monthly price",render:r=><strong>{money(r.monthly_price)} / month</strong>,value:r=>r.monthly_price},{label:"Devices",value:()=>"Unlimited"},{label:"Status",render:r=><Badge variant="outline" className={`badge ${r.active?"success":"muted"}`}>{r.active?"Active":"Inactive"}</Badge>,value:r=>r.active?"Active":"Inactive"},{label:"Actions",render:r=><div className="package-actions"><Button type="button" variant="outline" size="sm" onClick={()=>setEditing(r)}>Edit</Button><Button type="button" variant="ghost" size="sm" onClick={()=>action("offers",r.id,"toggle")}>{r.active?"Deactivate":"Activate"}</Button><Button type="button" variant="ghost" size="sm" onClick={()=>confirm(`Delete ${r.name}?`)&&action("offers",r.id,"delete")}>Delete</Button></div>,value:()=>"Manage offer"}]} rows={offers} empty="Add your first private offer using the form above."/></section></div>;
}
function SubscriptionActions({row,action}) { const [value,setValue]=useState(1),[unit,setUnit]=useState("days"); return <div className="action-stack">{row.status==="active"&&<><div className="extend-controls"><input type="number" min="1" value={value} onChange={e=>setValue(e.target.value)}/><select value={unit} onChange={e=>setUnit(e.target.value)}>{UNITS.map(u=><option key={u}>{u}</option>)}</select><button className="text-btn" onClick={()=>action("subscriptions",row.id,"extend",{value,unit})}>Extend</button></div><button className="text-btn" onClick={()=>action("subscriptions",row.id,"revoke")}>Revoke</button></>}{row.status!=="active"&&row.manual&&<button className="text-btn" onClick={()=>action("subscriptions",row.id,"manual")}>Reactivate</button>}</div>; }
