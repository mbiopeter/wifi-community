"use client";

import { Printer, ArrowDownToLine } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import DataTable from "./DataTable";
import ReportExportDialog from "./ReportExportDialog";

const dateTime = value => value ? new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(new Date(value)) : "—";
const money = value => `KES ${Number(value || 0).toLocaleString()}`;

export default function SystemPayments({ data }) {
  const columns = [
    { label: "Payment reference", value: row => row.reference },
    { label: "M-Pesa receipt", value: row => row.mpesa_reference || "—" },
    { label: "Phone", value: row => row.phone },
    { label: "Amount", value: row => money(row.amount) },
    { label: "Status", render: row => <Badge variant="outline" className={`badge ${row.status}`}>{row.status}</Badge>, value: row => row.status },
    { label: "Paid at", value: row => dateTime(row.paid_at) },
    { label: "Created", value: row => dateTime(row.created_at) },
    { label: "Receipt", render: row => <Button asChild type="button" variant="outline" size="sm" aria-label={`Print receipt for ${row.reference}`}><a href={`/admin-api/system-subscription/payments/${encodeURIComponent(row.reference)}/receipt`} target="_blank" rel="noreferrer"><Printer size={14}/> Print</a></Button>, value: () => "Print receipt" },
  ];

  return <section className="panel system-payments-panel">
    <div className="panel-heading system-payments-heading">
      <div><span className="eyebrow">SUBSCRIPTION BILLING</span><h2>System payment history</h2><p>Review each system renewal and print its receipt.</p></div>
      <ReportExportDialog endpoint="/admin-api/reports/system-payments.csv" title="Export system payment report" trigger={<Button variant="outline"><ArrowDownToLine size={15}/> Download system report</Button>}/>
    </div>
    <DataTable columns={columns} rows={data} empty="No system payments have been recorded yet."/>
  </section>;
}
