"use client";

import { useEffect, useState } from "react";
import { AlertTriangle, ArrowRight, BadgeCheck, Check, Clock3, Copy, KeyRound, LoaderCircle, ShieldCheck, Smartphone, Wifi } from "lucide-react";
import { request } from "../../lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";

export default function Portal() {
  const [packages, setPackages] = useState([]);
  const [packagesLoading, setPackagesLoading] = useState(true);
  const [profile, setProfile] = useState({});
  const [portalOnline, setPortalOnline] = useState(false);
  const [selected, setSelected] = useState(null);
  const [phone, setPhone] = useState("");
  const [message, setMessage] = useState(null);
  const [busy, setBusy] = useState(false);
  const [reconnect, setReconnect] = useState("");
  const [reconnectMessage, setReconnectMessage] = useState(null);
  const [success, setSuccess] = useState(null);
  const [copied, setCopied] = useState(false);
  const [claimOpen, setClaimOpen] = useState(false);
  const [claimPhone, setClaimPhone] = useState("");
  const [claimText, setClaimText] = useState("");
  const [claimBusy, setClaimBusy] = useState(false);
  const [claimError, setClaimError] = useState("");
  const [claimResult, setClaimResult] = useState(null);

  useEffect(() => {
    request("/api/packages").then(data => setPackages(Array.isArray(data) ? data : [])).catch(() => setPackages([])).finally(() => setPackagesLoading(false));
    let mounted = true;
    const refreshProfile = () => request("/api/portal").then(data => { if (mounted) { setProfile(data); setPortalOnline(true); } }).catch(() => { if (mounted) setPortalOnline(false); });
    refreshProfile();
    const refreshTimer = window.setInterval(refreshProfile, 15000);
    window.addEventListener("focus", refreshProfile);
    return () => {
      mounted = false;
      window.clearInterval(refreshTimer);
      window.removeEventListener("focus", refreshProfile);
    };
  }, []);

  function choosePlan(plan) {
    setSelected(plan);
    setPhone("");
    setMessage(null);
    setSuccess(null);
    setCopied(false);
  }

  async function startPayment(event) {
    event.preventDefault();
    setBusy(true);
    setMessage(null);
    setSuccess(null);
    try {
      const started = await request("/api/payments", {
        method: "POST",
        body: JSON.stringify({ package_id: selected.id, phone }),
      });
      setMessage({ text: started.message || "Payment prompt sent. Approve it on your phone.", kind: "ok" });
      const deadline = Date.now() + 240000;

      if (started.status === "failed") {
        setMessage({ text: started.message || "Payment failed after 4 minutes without confirmation.", kind: "error" });
        return;
      }

      async function poll() {
        try {
          const result = await request(`/api/payments/${encodeURIComponent(started.reference)}`);
          if (result.status === "success" && result.code) {
            setSuccess(result);
            return;
          }
          if (["failed", "cancelled", "abandoned", "expired"].includes(result.status)) {
            setMessage({ text: `Payment ${result.status}. No internet access has been granted.`, kind: "error" });
            return;
          }
          if (Date.now() < deadline) {
            setMessage({ text: "Waiting for M-Pesa approval…", kind: "" });
            window.setTimeout(poll, Math.min(5000, deadline - Date.now()));
          } else setMessage({ text: "Still checking the payment. Keep this page open or return to check your payment status.", kind: "" });
        } catch {
          if (Date.now() < deadline) window.setTimeout(poll, Math.min(5000, deadline - Date.now()));
          else setMessage({ text: "Still checking the payment. Keep this page open or return to check your payment status.", kind: "" });
        }
      }

      window.setTimeout(poll, 5000);
    } catch (error) {
      setMessage({ text: error.message, kind: /under maintenance/i.test(error.message) ? "warning" : "error" });
    } finally {
      setBusy(false);
    }
  }

  async function reconnectNow(event) {
    event.preventDefault();
    setReconnectMessage(null);
    try {
      const data = await request("/api/reconnect", {
        method: "POST",
        body: JSON.stringify({ code: reconnect, mac: new URLSearchParams(location.search).get("mac") || "" }),
      });
      setReconnectMessage({ text: data.message || "Connected. Enjoy your session.", kind: "ok" });
    } catch (error) {
      setReconnectMessage({ text: error.message, kind: "error" });
    }
  }

  async function copyCode() {
    try {
      await navigator.clipboard.writeText(success.code);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      setMessage({ text: "Select and copy the code manually.", kind: "error" });
    }
  }

  async function claimPayment(event) {
    event.preventDefault();
    setClaimBusy(true);
    setClaimError("");
    setClaimResult(null);
    try {
      const result = await request("/api/payments/claim", {
        method: "POST",
        body: JSON.stringify({ phone: claimPhone, message: claimText }),
      });
      setClaimResult(result);
    } catch (error) {
      setClaimError(error.message);
    } finally {
      setClaimBusy(false);
    }
  }

  const wifiName = profile.wifi_name || "Community Wi-Fi";

  return (
    <>
      <header className="top portal-top">
        <a className="brand" href="/" aria-label={`Community Wi-Fi, ${wifiName}`}><span className="portal-brand-mark"><Wifi size={20} aria-hidden="true" /></span><span className="portal-brand-copy"><strong>Community Wi-Fi</strong><small>{wifiName}</small></span></a>
        <span className={`status ${portalOnline ? "is-ready" : "is-checking"}`} role="status" aria-live="polite"><i />{portalOnline ? "Portal available" : "Checking portal"}</span>
      </header>
      <main className="portal-main">
        <section className="hero">
          <div className="hero-copy">
            <div className="hero-kicker"><span /> SIMPLE, FLEXIBLE WI-FI</div>
            <h1>Good internet.<br /><span>On your terms.</span></h1>
            <p>Choose a pass that fits your day, pay securely with M-Pesa, and get connected as soon as your payment is approved.</p>
            <div className="local-note"><ShieldCheck size={16} /> Secure M-Pesa checkout · access starts after approval</div>
          </div>
          <div className="hero-visual" aria-hidden="true">
            <span className="hero-orbit orbit-one"/><span className="hero-orbit orbit-two"/>
            <div className="hero-signal"><Wifi size={62} strokeWidth={1.5}/><span className="signal-dot"/></div>
            <div className="hero-network-card"><span className="network-card-mark"><Wifi size={16}/></span><span><strong>{wifiName}</strong><small>Choose a pass to get started</small></span><ArrowRight size={16}/></div>
            <span className="hero-spark spark-one"/><span className="hero-spark spark-two"/>
          </div>
        </section>

        <section id="packages" className="package-section">
          <div className="section-head">
            <div><div className="eyebrow">PLANS FOR EVERY DAY</div><h2>Choose your internet pass</h2><p>Simple pricing. Instant access after payment confirmation.</p></div>
            <Badge variant="secondary">Prices in KES</Badge>
          </div>
          <div className="plans">
            {packagesLoading && Array.from({ length: 3 }, (_, index) => <Card className="plan plan-loading" key={`plan-loading-${index}`} aria-hidden="true"><CardHeader className="plan-header"><Skeleton className="h-5 w-32"/><Skeleton className="h-3 w-48"/></CardHeader><CardContent className="plan-content"><Skeleton className="h-10 w-36"/><div className="plan-loading-details"><Skeleton className="h-7 w-24"/><Skeleton className="h-7 w-28"/></div></CardContent><CardFooter className="plan-footer"><Skeleton className="h-11 w-full"/></CardFooter></Card>)}
            {!packagesLoading && packages.map(plan => (
              <Card className="plan" key={plan.id}>
                <CardHeader className="plan-header">
                  <div className="plan-heading"><span className="plan-icon"><Wifi size={17}/></span><Badge variant="outline" className="plan-pass-label">WI-FI PASS</Badge></div>
                  <CardTitle className="plan-title">{plan.name}</CardTitle>
                  <CardDescription>{plan.description || "Reliable internet access for your devices."}</CardDescription>
                </CardHeader>
                <CardContent className="plan-content">
                  <div className="price-block"><div className="price"><small>KES</small> {Number(plan.price).toLocaleString()}</div><span className="price-caption">one-time payment</span></div>
                  <div className="plan-includes"><span><Clock3 size={15}/><span><small>VALID FOR</small><strong>{plan.duration_value} {plan.duration_unit}</strong></span></span><span><Smartphone size={15}/><span><small>DEVICES</small><strong>Up to {plan.max_devices}</strong></span></span>{plan.speed_mbps&&<span><Wifi size={15}/><span><small>SPEED</small><strong>{plan.speed_mbps} Mbps</strong></span></span>}</div>
                </CardContent>
                <CardFooter className="plan-footer">
                  <Button className="choose" onClick={() => choosePlan(plan)}>Get connected <ArrowRight size={16} /></Button>
                </CardFooter>
              </Card>
            ))}
            {!packagesLoading && !packages.length && <div className="empty"><span className="empty-icon"><Wifi size={21}/></span><strong>No passes are available right now</strong><span>Please check back shortly or contact support for help.</span></div>}
          </div>
        </section>

        <section className="reconnect">
          <div><div className="eyebrow">ALREADY HAVE A PASS?</div><h2>Reconnect to Wi-Fi</h2><p>Enter the eight-digit code from your previous purchase. Your pass keeps its original expiry time.</p></div>
          <form onSubmit={reconnectNow} className="reconnect-form">
            <Label htmlFor="reconnect-code">Reconnection code</Label>
            <div className="inline"><Input id="reconnect-code" inputMode="numeric" maxLength="8" pattern="[0-9]{8}" placeholder="00000000" required value={reconnect} onChange={event => setReconnect(event.target.value)} /><Button>Reconnect <ArrowRight size={15} /></Button></div>
            <div className={`message ${reconnectMessage?.kind || ""}`} role="status">{reconnectMessage?.text}</div>
          </form>
        </section>

        {profile.auto_resolve && <section className="claim-section">
          <div><div className="eyebrow">PAYMENT ALREADY MADE?</div><h2>Recover your access code</h2><p>Match your M-Pesa receipt to a verified payment on this phone number.</p></div>
          <Button variant="outline" className="claim-open-button" onClick={() => { setClaimOpen(true); setClaimError(""); setClaimResult(null); }}><BadgeCheck size={16}/> Claim a payment</Button>
        </section>}

        <section className="developer-section" aria-labelledby="developer-heading">
          <div><h2 id="developer-heading">About the developer</h2><p>Built by Mbiopeter, creating practical digital tools for businesses.</p></div>
          <a href="https://mbiopeter.co.ke" target="_blank" rel="noopener noreferrer">mbiopeter.co.ke <ArrowRight size={14} aria-hidden="true" /></a>
        </section>

        <footer className="portal-footer">
          <span>Need help? {profile.support_phone && <a href={`tel:${profile.support_phone}`}>{profile.support_phone}</a>} {profile.support_email && <a href={`mailto:${profile.support_email}`}>{profile.support_email}</a>}</span>
          <span><ShieldCheck size={14} /> Secure payments powered by Paystack</span>
        </footer>
      </main>

      <Dialog open={claimOpen} onOpenChange={setClaimOpen}>
        <DialogContent className="payment-modal claim-modal">
          <DialogHeader>
            <Badge variant="outline" className="dialog-badge">PAYMENT RECOVERY</Badge>
            <DialogTitle>{claimResult ? "Access code recovered" : "Recover your access code"}</DialogTitle>
            <DialogDescription>We’ll compare the M-Pesa receipt with your payment and verify it with the payment provider.</DialogDescription>
          </DialogHeader>
          {claimResult ? <div className="claim-success">
            <div className="success-icon"><Check size={22}/></div>
            <strong>{claimResult.package_name}</strong>
            <span>KES {Number(claimResult.amount).toLocaleString()} · {claimResult.phone}</span>
            <div className="code-label">YOUR RECONNECTION CODE</div>
            <code>{claimResult.code}</code>
            <p className="fine">Valid until {new Intl.DateTimeFormat(undefined, { timeZone: "Africa/Nairobi", dateStyle: "medium", timeStyle: "short" }).format(new Date(claimResult.expires_at))}</p>
          </div> : <form className="claim-form" onSubmit={claimPayment}>
            <Label htmlFor="claim-phone">M-Pesa phone number used for payment</Label>
            <Input id="claim-phone" type="tel" inputMode="tel" autoComplete="tel" placeholder="07XX XXX XXX" required value={claimPhone} onChange={event => setClaimPhone(event.target.value)}/>
            <Label htmlFor="claim-message">Paste the full successful M-Pesa message</Label>
            <textarea id="claim-message" className="claim-message" rows="5" maxLength="4000" placeholder="Example: UKL303CPC6 Confirmed. KSH5.00 sent to … on 21/11/26 at 2:46 PM …" required value={claimText} onChange={event => setClaimText(event.target.value)}/>
            {claimError && <div className="message error" role="alert">{claimError}</div>}
            <Button className="primary" disabled={claimBusy}>{claimBusy ? <><LoaderCircle className="portal-spinner" size={15}/>Checking payment…</> : <>Verify and recover code <ArrowRight size={16}/></>}</Button>
          </form>}
        </DialogContent>
      </Dialog>

      <Dialog open={Boolean(selected)} onOpenChange={open => { if (!open) setSelected(null); }}>
        {selected && (
          <DialogContent className="payment-modal">
            <DialogHeader>
              <Badge variant="outline" className="dialog-badge">M-PESA PAYMENT</Badge>
              <DialogTitle>{success ? "Payment confirmed" : selected.name}</DialogTitle>
              <DialogDescription>{selected.duration_value} {selected.duration_unit} · up to {selected.max_devices} device(s)</DialogDescription>
            </DialogHeader>
            <div className="summary"><strong>KES {Number(selected.price).toLocaleString()}</strong><span>{selected.duration_value} {selected.duration_unit} · {selected.max_devices} device(s)</span></div>
            {success ? (
              <div className="success">
                <div className="success-icon"><Check size={22} /></div>
                <p>{success.package_name} · valid until {new Intl.DateTimeFormat(undefined, { timeZone: "Africa/Nairobi", dateStyle: "medium", timeStyle: "short" }).format(new Date(success.expires_at))}</p>
                <div className="code-label">YOUR RECONNECTION CODE</div>
                <Button variant="outline" className="code" onClick={copyCode}>{copied ? <Check size={15} /> : <Copy size={15} />}{success.code}</Button>
                <p className="fine">Save this code to reconnect before your pass expires.</p>
                <Button variant="secondary" className="done-button" onClick={() => setSelected(null)}>Done</Button>
              </div>
            ) : (
              <>
                <form onSubmit={startPayment} className="payment-form">
                  <Label htmlFor="mpesa-phone">M-Pesa phone number</Label>
                  <Input id="mpesa-phone" type="tel" inputMode="tel" placeholder="07XX XXX XXX" autoComplete="tel" required value={phone} onChange={event => setPhone(event.target.value)} />
                  <Button className="primary" disabled={busy}>{busy ? "Sending request…" : <>Send payment prompt <ArrowRight size={16} /></>}</Button>
                  <p className="fine"><KeyRound size={13} /> We’ll send an STK Push. Enter your PIN on your phone to approve.</p>
                </form>
                <div className={`message payment-state ${message?.kind || ""}`} role="status" aria-live="polite">{message?.text && <span className="payment-state-icon">{message.kind === "error" || message.kind === "warning" ? <AlertTriangle size={14}/> : message.kind === "ok" ? <Check size={14}/> : <LoaderCircle className="portal-spinner" size={14}/>}</span>}{message?.text}</div>
              </>
            )}
          </DialogContent>
        )}
      </Dialog>
    </>
  );
}
