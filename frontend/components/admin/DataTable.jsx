"use client";

import { useMemo, useState } from "react";
import { ArrowLeft, ArrowRight, Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export default function DataTable({ columns, rows, empty = "No records found." }) {
  const [query, setQuery] = useState(""), [status, setStatus] = useState(""), [size, setSize] = useState(10), [page, setPage] = useState(1);
  const records = Array.isArray(rows) ? rows : Array.isArray(rows?.rows) ? rows.rows : Array.isArray(rows?.customers) ? rows.customers : [];
  const statusColumn = columns.find(column => /status|connection/i.test(column.label));
  const statuses = useMemo(() => [...new Set(records.map(row => statusColumn?.value(row)).filter(Boolean).map(String))].sort(), [records, statusColumn]);
  const filtered = records.filter(row => (!query || columns.map(column => column.value(row)).join(" ").toLowerCase().includes(query.toLowerCase())) && (!status || String(statusColumn?.value(row)) === status));
  const pages = Math.max(1, Math.ceil(filtered.length / size)), current = Math.min(page, pages), visible = filtered.slice((current - 1) * size, current * size);
  return <><div className="table-tools"><label className="table-search"><Search size={15} aria-hidden="true"/><Input type="search" placeholder="Filter this table…" aria-label="Filter table" value={query} onChange={event => { setQuery(event.target.value); setPage(1); }} /></label>{statusColumn && <label className="table-status-filter"><span>Status</span><select value={status} onChange={event => { setStatus(event.target.value); setPage(1); }}><option value="">All records</option>{statuses.map(value => <option key={value}>{value}</option>)}</select></label>}<span className="table-count">{filtered.length} records</span></div><div className="table-wrap"><table className="data-table"><thead><tr>{columns.map(column => <th key={column.label}>{column.label}</th>)}</tr></thead><tbody>{visible.map((row, index) => <tr key={row.id ?? row.reference ?? `${current}-${index}`}>{columns.map(column => <td key={column.label}>{column.render ? column.render(row) : column.value(row)}</td>)}</tr>)}{!visible.length && <tr><td colSpan={columns.length} className="empty-state">{empty}</td></tr>}</tbody></table></div><div className="table-pager"><span className="pager-summary">Showing {filtered.length ? (current - 1) * size + 1 : 0}–{Math.min(current * size, filtered.length)} of {filtered.length}</span><div className="pager-actions"><label>Rows <select className="page-size" value={size} onChange={event => { setSize(Number(event.target.value)); setPage(1); }}>{[10, 25, 50].map(value => <option key={value}>{value}</option>)}</select></label><Button variant="outline" size="icon" className="pager-button" aria-label="Previous page" disabled={current <= 1} onClick={() => setPage(current - 1)}><ArrowLeft size={14}/></Button><Button variant="outline" size="icon" className="pager-button" aria-label="Next page" disabled={current >= pages} onClick={() => setPage(current + 1)}><ArrowRight size={14}/></Button></div></div></>;
}
