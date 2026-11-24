"use client";

import { cloneElement, useState } from "react";
import { ArrowDownToLine, CalendarDays } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";

const localDate = value => `${value.getFullYear()}-${String(value.getMonth() + 1).padStart(2, "0")}-${String(value.getDate()).padStart(2, "0")}`;
const today = new Date();
const firstOfMonth = new Date(today.getFullYear(), today.getMonth(), 1);

export default function ReportExportDialog({ endpoint, title, trigger }) {
  const [open, setOpen] = useState(false);
  const [dateFrom, setDateFrom] = useState(() => localDate(firstOfMonth));
  const [dateTo, setDateTo] = useState(() => localDate(today));
  const invalidRange = !dateFrom || !dateTo || dateTo < dateFrom;
  const url = `${endpoint}?from=${encodeURIComponent(dateFrom)}&to=${encodeURIComponent(dateTo)}`;

  return <>
    {cloneElement(trigger, { onClick: event => { trigger.props.onClick?.(event); setOpen(true); } })}
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogContent className="report-export-dialog">
        <DialogHeader>
          <span className="report-dialog-icon"><CalendarDays size={18}/></span>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription>Select the dates to include in your CSV report.</DialogDescription>
        </DialogHeader>
        <div className="report-date-range">
          <label>From<Input type="date" value={dateFrom} max={dateTo || undefined} onChange={event => setDateFrom(event.target.value)} required/></label>
          <label>To<Input type="date" value={dateTo} min={dateFrom || undefined} max={localDate(today)} onChange={event => setDateTo(event.target.value)} required/></label>
        </div>
        {invalidRange && <p className="report-date-error" role="alert">Choose a valid date range.</p>}
        <div className="report-dialog-actions">
          <Button type="button" variant="outline" onClick={() => setOpen(false)}>Cancel</Button>
          <Button type="button" disabled={invalidRange} onClick={() => { window.location.assign(url); setOpen(false); }}><ArrowDownToLine size={15}/> Download CSV</Button>
        </div>
      </DialogContent>
    </Dialog>
  </>;
}
