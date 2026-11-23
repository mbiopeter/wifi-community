"use client";

import { useCallback, useEffect, useState } from "react";
import { ArrowRight, CheckCircle2, Clock3, CreditCard, LoaderCircle, ShieldCheck, Wifi } from "lucide-react";
import { adminApi } from "../../lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";

const dateTime = value => value ? new Intl.DateTimeFormat(undefined, { timeZone: "Africa/Nairobi", dateStyle: "medium", timeStyle: "short" }).format(new Date(value)) : "Not paid yet";

export default function SystemSubscriptionCard({ data, csrf, onRefresh, locked = false }) {
  const [clock, setClock] = useState(Date.now());
  const [phone, setPhone] = useState(data?.phone || "");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [reference, setReference] = useState("");
  const [disputeOpen, setDisputeOpen] = useState(false);
  const [disputePhone, setDisputePhone] = useState(data?.phone || "");
  const [disputeText, setDisputeText] = useState("");
  const [disputeBusy, setDisputeBusy] = useState(false);
  const [disputeError, setDisputeError] = useState("");

  useEffect(() => { if (data?.phone) setPhone(data.phone); }, [data?.phone]);
  useEffect(() => { const timer = window.setInterval(() => setClock(Date.now()), 60000); return () => window.clearInterval(timer); }, []);

  const monitorPayment = useCallback((paymentReference) => {
    setReference(paymentReference); setBusy(true);
    // Match the customer payment flow and the server's four-minute pending
    // payment window so a valid M-Pesa approval is not reported as timed out
    // while the customer flow would still be checking.
    const deadline = Date.now() + 240000;
    let lastProblem = "";
    const poll = async (finalCheck = false) => {
      try {
        const result = await adminApi(`system-subscription/payment/${encodeURIComponent(paymentReference)}`);
        if ((result.payment_status === "success" && result.payment_reference === paymentReference) || (result.latest_payment?.reference === paymentReference && result.latest_payment.status === "success")) {
          setMessage(result.payment_message || "Payment confirmed. System access is active for 30 days.");
          setBusy(false); setReference(""); onRefresh?.(); return;
        }
        if (["failed", "cancelled", "abandoned", "expired"].includes(result.status)) {
          setError(result.message || "System subscription payment failed."); setBusy(false); setReference(""); onRefresh?.(); return;
        }
        if (result.message) setMessage(result.message);
        if (Date.now() < deadline) window.setTimeout(() => poll(), Math.min(5000, deadline - Date.now()));
        else if (!finalCheck) window.setTimeout(() => poll(true), 250);
        else { setError(lastProblem || "We could not confirm this payment within 4 minutes. If M-Pesa confirmed it, paste the message below to reconfirm."); setBusy(false); setReference(""); onRefresh?.(); }
      } catch (pollError) {
        lastProblem = pollError.message || "Paystack verification is temporarily unavailable.";
        if (Date.now() < deadline) window.setTimeout(() => poll(), Math.min(5000, deadline - Date.now()));
        else if (!finalCheck) window.setTimeout(() => poll(true), 250);
        else { setError(`${lastProblem} We could not confirm this payment within 4 minutes. If M-Pesa confirmed it, paste the message below to reconfirm.`); setBusy(false); setReference(""); onRefresh?.(); }
      }
    };
    window.setTimeout(poll, 0);
  }, [onRefresh]);

  useEffect(() => {
    const latest = data?.latest_payment;
    if (latest?.status === "pending" && latest.reference && latest.reference !== reference) {
      setMessage(latest.message || "A system subscription prompt is awaiting approval.");
      monitorPayment(latest.reference);
    }
  }, [data?.latest_payment?.reference, data?.latest_payment?.status, reference, monitorPayment]);

  useEffect(() => {
    if (data?.latest_payment?.status === "success" && /could not confirm this payment/i.test(error)) {
      setError("");
      setMessage("Payment confirmed. System access is active for 30 days.");
    }
  }, [data?.latest_payment?.status, data?.latest_payment?.reference, error]);

  async function sendPrompt(event) {
    event.preventDefault();
    setBusy(true); setError(""); setMessage(""); setReference("");
    try {
      const started = await adminApi("system-subscription/charge", { method: "POST", csrf, body: JSON.stringify({ phone }) });
      if (started.status === "failed") { setError(started.message || "System subscription payment failed after 4 minutes without confirmation."); setBusy(false); return; }
      setMessage(started.message || "M-Pesa prompt sent. Approve it on your phone.");
      monitorPayment(started.reference);
    } catch (requestError) {
      setError(requestError.message);
      setBusy(false);
    }
  }

  async function reconfirmPayment(event) {
    event.preventDefault();
    setDisputeBusy(true); setDisputeError("");
    try {
      const result = await adminApi("system-subscription/reconcile", { method: "POST", csrf, body: JSON.stringify({ phone: disputePhone, message: disputeText, reference: data?.latest_payment?.reference || "" }) });
      if (result.payment_status === "already_used") {
        setMessage(result.message || "This M-Pesa transaction has already been counted. No extra days were added.");
        setError(""); setDisputeText(""); setDisputeOpen(false); onRefresh?.(); return;
      }
      if (result.payment_status !== "success") throw new Error(result.message || "The payment could not be verified.");
      setMessage(result.payment_message || "M-Pesa receipt verified. System access is active for 30 days.");
      setError(""); setDisputeText(""); setDisputeOpen(false); onRefresh?.();
    } catch (reconcileError) {
      setDisputeError(reconcileError.message);
    } finally {
      setDisputeBusy(false);
    }
  }

  const currentUntil = data?.status === "active" ? data.paid_until : data?.trial_until;
  const statusLabel = data?.status === "active" ? "PAID PLAN" : data?.status === "free" ? "FREE PERIOD" : "PAYMENT REQUIRED";
  const remainingMs = currentUntil ? Math.max(0, new Date(currentUntil).getTime() - clock) : 0;
  const remainingDays = Math.floor(remainingMs / 86400000), remainingHours = Math.floor(remainingMs % 86400000 / 3600000);

  return <Card className={`system-subscription-card ${locked ? "is-locked" : ""}`}>
    <div className="system-card-heading">
      <div><div className="eyebrow">SYSTEM SUBSCRIPTION</div><h2>{locked ? "Restore system access" : "Keep this system active"}</h2><p>{data?.status !== "expired" ? "Paying early carries your remaining access forward, then adds 30 days." : "30 days of access for this Wi-Fi system."}</p></div>
      <Badge className={`system-status-badge ${data?.status || "expired"}`}>{statusLabel}</Badge>
    </div>
    <div className="system-bank-card">
      <div className="bank-card-top"><span><Wifi size={17}/> WI-FI SYSTEM</span><CreditCard size={21}/></div>
      <div className="bank-card-amount">KES {Number(data?.amount || 1000).toLocaleString()}</div>
      <div className="bank-card-bottom"><span>{data?.status === "active" ? "ACCESS UNTIL" : data?.status === "free" ? "FREE ACCESS UNTIL" : "ACCESS EXPIRED"}<strong>{currentUntil ? dateTime(currentUntil) : "Pay to activate"}</strong></span><span className="bank-card-chip" aria-hidden="true"/></div>
    </div>
    <div className="system-card-facts">
      <div><span>Subscription countdown</span><strong>{data?.status === "expired" ? "Expired" : `${remainingDays}d ${remainingHours}h remaining`}</strong></div>
      <div><span>System Paystack keys</span><strong className={data?.paystack_configured && data?.public_key_configured && data?.webhook_secret_configured ? "status-good" : "status-warn"}>{data?.paystack_configured ? `Secret ready · Public ${data?.public_key_configured ? "ready" : "missing"} · Webhook ${data?.webhook_secret_configured ? "ready" : "missing"}` : "Secret missing"}</strong></div>
    </div>
    <form className="system-payment-form" onSubmit={sendPrompt}>
      <label htmlFor={locked ? "locked-system-phone" : "settings-system-phone"}>Phone number for the M-Pesa prompt</label>
      <div className="system-phone-row"><Input id={locked ? "locked-system-phone" : "settings-system-phone"} type="tel" inputMode="tel" autoComplete="tel" placeholder="07XX XXX XXX" value={phone} onChange={event => setPhone(event.target.value)} required/><Button className="button button-primary" disabled={busy || !data?.paystack_configured}>{busy ? <><LoaderCircle className="spin" size={15}/> Waiting for payment</> : <>Pay KES {Number(data?.amount || 1000).toLocaleString()} <ArrowRight size={15}/></>}</Button></div>
      {!data?.paystack_configured && <small className="system-key-hint">Add the separate SYSTEM_SUBSCRIPTION_PAYSTACK_SECRET_KEY to the server .env to enable the prompt.</small>}
      {message && <div className="notice success system-payment-message"><CheckCircle2 size={15}/>{message}{reference && <small>Reference {reference}</small>}</div>}
      {error && <div className="notice error system-payment-message">{error}</div>}
      <Button type="button" variant="outline" className="system-dispute-trigger" onClick={() => { setDisputeError(""); setDisputePhone(phone); setDisputeOpen(true); }}>Dispute or reconfirm a payment</Button>
    </form>
    {locked && <div className="system-lock-note"><ShieldCheck size={16}/> Navigation remains available. System content unlocks after the payment is verified.</div>}
    {!locked && data?.latest_payment?.status === "pending" && <div className="system-pending-note"><Clock3 size={14}/> Latest system payment is waiting for M-Pesa approval.</div>}
    <Dialog open={disputeOpen} onOpenChange={setDisputeOpen}>
      <DialogContent className="system-dispute-modal">
        <DialogHeader><DialogTitle>Reconfirm a system payment</DialogTitle><DialogDescription>Paste the complete successful M-Pesa message. We will find its receipt in Paystack and check the system subscription amount, phone, and transaction time. Each receipt can add 30 days only once.</DialogDescription></DialogHeader>
        <form className="system-dispute-form" onSubmit={reconfirmPayment}>
          <label htmlFor={locked ? "locked-system-dispute-phone" : "system-dispute-phone"}>Mobile number used for the payment</label>
          <Input id={locked ? "locked-system-dispute-phone" : "system-dispute-phone"} type="tel" inputMode="tel" autoComplete="tel" placeholder="07XX XXX XXX" value={disputePhone} onChange={event => setDisputePhone(event.target.value)} required/>
          <label htmlFor={locked ? "locked-system-dispute-message" : "system-dispute-message"}>Full M-Pesa confirmation message</label>
          <textarea id={locked ? "locked-system-dispute-message" : "system-dispute-message"} value={disputeText} onChange={event => setDisputeText(event.target.value)} placeholder="e.g. ABC123XYZ9 Confirmed. KSH... sent to PAYSTACK PAYMENTS KENYA LIMITED..." rows={6} required/>
          <small>The mobile number and message are matched against Paystack. A successful verification activates the system subscription; the message alone never marks a payment as paid.</small>
          {disputeError && <div className="notice error">{disputeError}</div>}
          <div className="system-dispute-actions"><Button type="button" variant="outline" onClick={() => setDisputeOpen(false)}>Cancel</Button><Button type="submit" disabled={disputeBusy || !disputePhone.trim() || !disputeText.trim()}>{disputeBusy ? <><LoaderCircle className="spin" size={15}/> Verifying payment</> : "Verify payment"}</Button></div>
        </form>
      </DialogContent>
    </Dialog>
  </Card>;
}
