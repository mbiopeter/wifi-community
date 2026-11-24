"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ArrowDownToLine, ArrowRight, Bell, CircleDollarSign, CreditCard, LayoutDashboard, Laptop, LogOut, Menu, Package, Settings2, UsersRound, Clock3, Wifi, AlertTriangle, CheckCircle2, Info, X, Eye, EyeOff, LockKeyhole, UserRound, ReceiptText, Search } from "lucide-react";
import { adminApi, request } from "../../lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import DataTable from "./DataTable";
import DashboardAnalytics, { SectionSkeleton } from "./DashboardAnalytics";
import SettingsPanel from "./SettingsPanel";
import SystemSubscriptionCard from "./SystemSubscriptionCard";
import SystemPayments from "./SystemPayments";
import ReportExportDialog from "./ReportExportDialog";

const NAV = [["dashboard", "Overview", LayoutDashboard], ["customers", "Customers", UsersRound], ["subscriptions", "Subscriptions", Clock3], ["devices", "Devices", Laptop], ["payments", "Payments", CreditCard], ["system-payments", "System payments", ReceiptText], ["packages", "Packages", Package], ["settings", "Settings", Settings2]];
const NAV_GROUPS = [["Workspace", [NAV[0]]], ["Customers", NAV.slice(1, 3)], ["Money", NAV.slice(4, 6)], ["Network", [NAV[3]]], ["Manage", NAV.slice(6)]];
const UNITS = ["minutes", "hours", "days", "weeks", "months"];
const money = value => `KES ${Number(value || 0).toLocaleString()}`;
const date = value => value ? new Date(value).toLocaleString() : "—";

export default function AdminApp() {
  const [session, setSession] = useState(null), [csrf, setCsrf] = useState(""), [pageData, setPageData] = useState(null), [systemAccess, setSystemAccess] = useState(null), [notificationsOpen, setNotificationsOpen] = useState(false), [mobileNavOpen, setMobileNavOpen] = useState(false), [error, setError] = useState(""), [toast, setToast] = useState(""), [toastTone, setToastTone] = useState("success"), [collapsed, setCollapsed] = useState(false), [globalSearch, setGlobalSearch] = useState("");
  const [identity, setIdentity] = useState({ business_name: "Community Wi-Fi", wifi_name: "Wi-Fi network" });
  const [search, setSearch] = useState(""), [busy, setBusy] = useState(false);
  const pathname = usePathname();
  const notifyToast = useCallback((message, tone = "success") => { setToastTone(tone); setToast(message); }, []);
  const section = pathname?.split("/").filter(Boolean)[1] || "dashboard";
  const active = NAV.some(item => item[0] === section) ? section : "dashboard";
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
        const resource = active === "dashboard" ? "dashboard" : active === "system-payments" ? "system-subscription/payments" : active;
        const data = await adminApi(`${resource}${active === "customers" && search ? `?q=${encodeURIComponent(search)}` : ""}`);
        if (requestId !== loadSequence.current) return;
        setPageData(data);
        if (data?.values) setIdentity({ business_name: data.values.business_name || "Community Wi-Fi", wifi_name: data.values.wifi_name || "Wi-Fi network" });
      }
    } catch (e) { if (requestId === loadSequence.current) setError(e.message); }
  }, [active, search]);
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
  async function login(event) { event.preventDefault(); const data = new FormData(event.currentTarget); setBusy(true); setError(""); try { await request("/admin-api/session", { method: "POST", csrf, body: JSON.stringify({ username: data.get("username"), password: data.get("password") }) }); location.assign("/admin"); } catch (e) { setError(e.message); } finally { setBusy(false); } }
  async function logout() { try { await request("/admin-api/session", { method: "DELETE", csrf }); setSession({ authenticated: false, csrf }); location.assign("/admin/login"); } catch (e) { setError(e.message); } }

  if (!session) return null;
  if (!session.authenticated) return <Login csrf={csrf} onSubmit={login} busy={busy} error={error} identity={identity} />;

  const heading = NAV.find(item => item[0] === active)?.[1] || "Overview";
  const notifications = systemAccess?.notifications || [];
  return <div className={`app-shell ${collapsed ? "is-collapsed" : ""} ${mobileNavOpen ? "mobile-nav-open" : ""}`} id="appShell">
    {mobileNavOpen&&<button type="button" className="sidebar-backdrop" aria-label="Close navigation" onClick={()=>setMobileNavOpen(false)}/>}
    <aside className={`sidebar ${mobileNavOpen?"mobile-open":""}`}><Link className="brand" href="/admin"><span className="brand-mark">{identity.business_name?.trim()?.charAt(0)?.toUpperCase() || "W"}</span><span className="brand-copy"><strong>{identity.business_name}</strong><small>CONTROL CENTER</small></span></Link><nav className="main-nav">{NAV_GROUPS.map(([group, items]) => <div className="nav-group" key={group}><div className="nav-caption">{group}</div>{items.map(([key, label, Icon]) => <Link className={`nav-link ${active === key ? "active" : ""}`} href={key === "dashboard" ? "/admin" : `/admin/${key}`} key={key} title={label}><span className="nav-icon"><Icon size={17}/></span><span className="nav-text">{label}</span></Link>)}</div>)}</nav><div className="sidebar-bottom"><div className="workspace-card"><span className="status-pulse"/><span className="workspace-copy"><strong>{identity.wifi_name}</strong><small>Workspace online</small></span></div><Button variant="ghost" className="signout" onClick={logout}><LogOut size={17}/><span className="nav-text">Sign out</span></Button></div></aside>
    <main className="main-area">
      <header className="topbar"><div className="topbar-left"><Button variant="ghost" size="icon" className="icon-button sidebar-toggle" aria-label={mobileNavOpen?"Close navigation":"Open navigation"} aria-expanded={mobileNavOpen} onClick={()=>{if(window.matchMedia("(max-width: 760px)").matches)setMobileNavOpen(open=>!open);else{const value=!collapsed;setCollapsed(value);localStorage.setItem("admin-sidebar-collapsed",value?"1":"0");}}}><Menu size={18}/></Button><div className="crumb"><span>Workspace</span><b>/</b><strong>{heading}</strong></div></div><div className="global-search"><Search size={15}/><input aria-label="Search admin sections" placeholder="Search anything..." value={globalSearch} onChange={event=>setGlobalSearch(event.target.value)} onKeyDown={event=>{if(event.key==="Escape")setGlobalSearch("");if(event.key==="Enter"){const match=NAV.find(([,label])=>label.toLowerCase().includes(globalSearch.trim().toLowerCase()));if(match)location.assign(match[0]==="dashboard"?"/admin":`/admin/${match[0]}`);}}}/><kbd>⌘ K</kbd>{globalSearch.trim()&&<div className="global-search-results">{NAV.filter(([,label])=>label.toLowerCase().includes(globalSearch.trim().toLowerCase())).map(([key,label,Icon])=><Link href={key==="dashboard"?"/admin":`/admin/${key}`} key={key} onClick={()=>setGlobalSearch("")}><Icon size={15}/>{label}<ArrowRight size={13}/></Link>)}{!NAV.some(([,label])=>label.toLowerCase().includes(globalSearch.trim().toLowerCase()))&&<span>No matching sections</span>}</div>}</div>
        <div className="topbar-right"><span className="topbar-date">{new Intl.DateTimeFormat(undefined, { weekday: "short", month: "short", day: "numeric", year: "numeric" }).format(new Date())}</span><div className="notification-wrap" ref={notificationWrapRef}><Button variant="ghost" size="icon" className="notification-trigger" aria-label={`Unread system notifications${notifications.length ? ` (${notifications.length})` : ""}`} aria-expanded={notificationsOpen} onClick={() => { setNotificationsOpen(open => !open); refreshSystemAccess(); }}><Bell size={18}/>{notifications.length > 0 && <span className="notification-count">{notifications.length}</span>}</Button>{notificationsOpen && <section className="notification-popover" role="dialog" aria-label="Unread system notifications"><div className="notification-popover-head"><div><strong>Unread notifications</strong><small>Showing the 10 newest unread updates</small></div><Button variant="ghost" size="icon" className="notification-close" aria-label="Close notifications" onClick={() => setNotificationsOpen(false)}><X size={15}/></Button></div>{notifications.length ? <div className="notification-list">{notifications.map((item,index) => { const Icon = item.type === "error" ? AlertTriangle : item.type === "success" ? CheckCircle2 : Info; return <article className={`notification-item ${item.type}`} key={`${item.id||item.title||"notification"}-${index}`}><Icon size={17}/><div className="notification-copy"><strong>{item.title}</strong><p>{item.message}</p><small className="notification-time">{item.created_at ? date(item.created_at) : ""}</small></div><button className="notification-mark-read" type="button" aria-label={`Mark ${item.title} as read`} onClick={() => markNotificationRead(item.id)}>Mark read</button></article>; })}</div> : <div className="notification-empty">You’re all caught up.</div>}</section>}</div><span className="avatar">{identity.business_name.slice(0, 1).toUpperCase()}</span></div>
      </header>
      <div className="page-content" ref={pageContentRef}>{!systemAccess?.locked && <div className="page-heading"><div><div className="eyebrow">ADMINISTRATION</div><h1>{heading}</h1><p className="page-subtitle">{active === "dashboard" ? "Monitor performance and manage your Wi-Fi business." : `Manage your ${heading.toLowerCase()} workspace.`}</p></div>{active === "dashboard" && <ReportExportDialog endpoint="/admin-api/reports/payments.csv" title="Export payment report" trigger={<Button variant="outline" className="button button-light"><ArrowDownToLine size={15}/> Download report</Button>}/>}</div>}
        {systemAccess?.locked ? <SystemSubscriptionCard data={systemAccess} csrf={csrf} onRefresh={refreshSystemAccess} onToast={notifyToast} locked/> : renderSection(active, pageData, save, action, search, setSearch, busy, systemAccess, refreshSystemAccess, csrf, notifyToast)}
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

function renderSection(active, data, save, action, search, setSearch, busy, systemAccess, refreshSystemAccess, csrf, onToast) {
  if (!data) return <SectionSkeleton section={active}/>;
  if (active === "system-payments") return <SystemPayments data={data}/>;
  if (active === "dashboard") {
    const stats = data.stats || {};
    const metrics = [["Total customers", "customers", "blue", UsersRound], ["Active passes", "active", "green", Wifi], ["Revenue today", "today", "violet", CircleDollarSign], ["Pending payments", "pending", "amber", Clock3]];
    const accessLabel = systemAccess?.status === "active" ? "Active" : systemAccess?.status === "trial" ? "Trial" : systemAccess?.status || "Checking";
    const remainingDays = systemAccess?.days_remaining;
    return <><section className="dashboard-welcome"><div className="dashboard-welcome-copy"><span className="dashboard-overline">BUSINESS OVERVIEW</span><h2>Your network at a glance</h2><p>Track customer access, collections and subscription activity from one place.</p></div><div className="dashboard-welcome-tools"><span className={`plan-status-pill ${systemAccess?.status === "active" ? "is-active" : ""}`}><i/>{accessLabel}{remainingDays !== null && remainingDays !== undefined && Number.isFinite(Number(remainingDays)) ? <small>{remainingDays} days left</small> : null}</span><Link className="dashboard-quick-link primary" href="/admin/system-payments"><ReceiptText size={15}/> Billing history <ArrowRight size={14}/></Link></div></section><section className="kpi-grid">{metrics.map(([label, key, tone, Icon]) => <Card className="kpi-card" key={key}><div className="kpi-top"><span className="kpi-label">{label}</span><span className={`kpi-icon ${tone}`}><Icon size={16} strokeWidth={2}/></span></div><strong>{key === "today" ? money(stats[key]) : stats[key]}</strong><div className="kpi-foot"><span className="kpi-hint">{key === "today" ? "Successful transactions" : key === "customers" ? "Registered accounts" : key === "active" ? "Currently in service" : "Awaiting confirmation"}</span></div></Card>)}</section><DashboardAnalytics daily={data.daily || []} heatmap={data.revenue_heatmap || []} passMix={data.pass_mix || []}/><section className="secondary-stats"><div><span>All-time revenue</span><strong>{money(stats.revenue)}</strong></div><div><span>Expired passes</span><strong>{stats.expired}</strong></div><div><span>Authorized devices</span><strong>{stats.devices}</strong></div></section><section className="panel table-panel"><div className="panel-heading"><div><h2>Recent transactions</h2><p>The latest customer payments</p></div><Link className="inline-link" href="/admin/payments">View transactions <ArrowRight size={13}/></Link></div><DataTable columns={[{label:"Reference",value:r=>r.mpesa_reference || r.reference},{label:"Customer",value:r=>r.phone},{label:"Amount",value:r=>money(r.amount)},{label:"Status",render:r=><Badge variant="outline" className={`badge ${r.status}`}>{r.status}</Badge>,value:r=>r.status},{label:"Date",value:r=>date(r.created_at)}]} rows={data.recent||[]} empty="No payments recorded yet."/></section></>;
  }
  if (active === "packages") return <PackagesSection data={data} save={save} action={action} busy={busy}/>;
  if (active === "customers") return <section className="panel"><form className="search" onSubmit={e=>{e.preventDefault();setSearch(new FormData(e.currentTarget).get("q"));}}><input name="q" value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search phone or name"/><button className="btn">Search</button></form><DataTable columns={[{label:"Phone",value:r=>r.phone},{label:"Name",value:r=>r.full_name||"—"},{label:"Subscriptions",value:r=>r.subscriptions},{label:"Code",value:r=>r.code||"—"},{label:"Status",value:r=>r.active?"Active":"Suspended"},{label:"Action",render:r=><button className="text-btn" onClick={()=>action("customers",r.id,"toggle")}>{r.active?"Suspend":"Reactivate"}</button>,value:()=>"Manage"}]} rows={data} empty="No customers found."/></section>;
  if (active === "payments") return <section className="panel"><div className="panel-head"><h2>Transactions</h2><span>Most recent 500</span></div><DataTable columns={[{label:"Reference",value:r=>r.mpesa_reference || r.reference},{label:"Customer",value:r=>r.phone},{label:"Package",value:r=>r.package_name||"—"},{label:"Amount",value:r=>money(r.amount)},{label:"Method",value:r=>`${r.provider} · ${r.method}`},{label:"Status",render:r=><Badge variant="outline" className={`badge ${r.status}`}>{r.status}</Badge>,value:r=>r.status},{label:"Verified",value:r=>r.verified?"Yes":"No"},{label:"Date",value:r=>date(r.created_at)}]} rows={data}/></section>;
  if (active === "devices") return <section className="panel"><DataTable columns={[{label:"MAC address",value:r=>r.mac},{label:"Customer",value:r=>r.phone||"—"},{label:"IP",value:r=>r.ip||"—"},{label:"Last seen",value:r=>date(r.last_seen)},{label:"Connection",value:r=>r.blocked?"Blocked":r.authorized?"Authorized":"Disconnected"},{label:"Action",render:r=><div className="action-stack"><button className="text-btn" onClick={()=>action("devices",r.id,r.blocked?"unblock":"block")}>{r.blocked?"Unblock":"Block"}</button><button className="text-btn" onClick={()=>action("devices",r.id,"disconnect")}>Disconnect</button><button className="text-btn" onClick={()=>confirm("Remove this device?")&&action("devices",r.id,"remove")}>Remove</button></div>,value:()=>"Manage"}]} rows={data} empty="No associated devices."/></section>;
  if (active === "subscriptions") return <><section className="panel"><DataTable columns={[{label:"Customer",value:r=>r.phone},{label:"Package snapshot",value:r=>`${r.package_name} · ${money(r.price)}${r.manual?" · Manual activation":""}`},{label:"Status",value:r=>r.status},{label:"Start",value:r=>date(r.starts_at)},{label:"Expiry",value:r=>date(r.expires_at)},{label:"Devices",value:r=>r.max_devices},{label:"Reconnect code",value:r=>r.code||"—"},{label:"Actions",render:r=><SubscriptionActions row={r} action={action}/>,value:()=>"Manage"}]} rows={data.subscriptions||[]} empty="No subscriptions yet."/></section></>;
  if (active === "settings") return <SettingsPanel data={data} save={save} systemAccess={systemAccess} csrf={csrf} refreshSystemAccess={refreshSystemAccess} onToast={onToast}/>;
  return null;
}

function PackagesSection({data,save,action,busy}) {
  const [editing,setEditing]=useState(null);
  async function submit(event) {
    event.preventDefault();
    const values=Object.fromEntries(new FormData(event.currentTarget));
    const result=await save("packages",{...(editing?{id:editing.id}:{}),...values,active:values.active==="1"},editing?"Package updated":"Package added");
    if(result)setEditing(null);
  }
  return <div className="packages-workspace">
    <section className="panel package-form-panel"><div className="panel-heading"><div><span className="eyebrow">PACKAGE CATALOG</span><h2>{editing?`Edit ${editing.name}`:"Add a package"}</h2><p>{editing?"Update the package details and save your changes.":"Set the price, duration, and device limit customers can purchase."}</p></div>{editing&&<Button type="button" variant="outline" onClick={()=>setEditing(null)}>Cancel edit</Button>}</div>
      <form key={editing?.id||"new-package"} className="form-grid package-form" onSubmit={submit}>
        <label>Package name<input name="name" defaultValue={editing?.name||""} required/></label><label>Price in KES<input name="price" type="number" min="1" step="1" defaultValue={editing?.price||""} required/></label><label>Duration<input name="duration_value" type="number" min="1" defaultValue={editing?.duration_value||""} required/></label><label>Duration unit<select name="duration_unit" defaultValue={editing?.duration_unit||"days"}>{UNITS.map(unit=><option key={unit}>{unit}</option>)}</select></label><label>Maximum devices<input name="max_devices" type="number" min="1" defaultValue={editing?.max_devices||1} required/></label><label>Description<input name="description" defaultValue={editing?.description||""}/></label><label>Status<select name="active" defaultValue={editing?editing.active?"1":"0":"1"}><option value="1">Active</option><option value="0">Inactive</option></select></label>
        <div className="package-form-actions"><Button type="submit" disabled={busy}>{editing?"Save changes":"Add package"}</Button></div>
      </form>
    </section>
    <section className="panel package-table-panel"><div className="panel-heading"><div><h2>Packages</h2><p>Manage the plans available in your customer portal.</p></div><Badge variant="outline">{data.length} total</Badge></div>
      <DataTable columns={[{label:"Package",render:r=><div className="package-name-cell"><strong>{r.name}</strong><small>{r.description||"No description"}</small></div>,value:r=>`${r.name} ${r.description||""}`},{label:"Price",render:r=><strong>{money(r.price)}</strong>,value:r=>money(r.price)},{label:"Duration",value:r=>`${r.duration_value} ${r.duration_unit}`},{label:"Devices",value:r=>`${r.max_devices} max`},{label:"Subscriptions",value:r=>r.subscriptions},{label:"Status",render:r=><Badge variant="outline" className={`badge ${r.active?"success":"muted"}`}>{r.active?"Active":"Inactive"}</Badge>,value:r=>r.active?"Active":"Inactive"},{label:"Actions",render:r=><div className="package-actions"><Button type="button" variant="outline" size="sm" onClick={()=>{setEditing(r);document.querySelector(".package-form-panel")?.scrollIntoView({behavior:"smooth",block:"start"});}}>Edit</Button><Button type="button" variant="ghost" size="sm" onClick={()=>confirm(`Archive ${r.name}?`)&&action("packages",r.id,"archive")}>Archive</Button></div>,value:()=>"Edit or archive"}]} rows={data} empty="Add your first package using the form above."/>
    </section>
  </div>;
}
function SubscriptionActions({row,action}) { const [value,setValue]=useState(1),[unit,setUnit]=useState("days"); return <div className="action-stack">{row.status==="active"&&<><div className="extend-controls"><input type="number" min="1" value={value} onChange={e=>setValue(e.target.value)}/><select value={unit} onChange={e=>setUnit(e.target.value)}>{UNITS.map(u=><option key={u}>{u}</option>)}</select><button className="text-btn" onClick={()=>action("subscriptions",row.id,"extend",{value,unit})}>Extend</button></div><button className="text-btn" onClick={()=>action("subscriptions",row.id,"revoke")}>Revoke</button></>}{row.status!=="active"&&row.manual&&<button className="text-btn" onClick={()=>action("subscriptions",row.id,"manual")}>Reactivate</button>}</div>; }
