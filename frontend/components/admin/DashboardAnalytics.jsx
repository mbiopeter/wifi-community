"use client";

import { Area, AreaChart, CartesianGrid, Tooltip, XAxis, YAxis } from "recharts";
import { ChartContainer, ChartTooltipContent } from "@/components/ui/chart";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

const chartConfig = {
  revenue: { label: "Revenue", color: "#087f68" },
  customers: { label: "Paying customers", color: "#7caf96" },
};
const week = [
  { value: 1, label: "Monday", short: "Mon" },
  { value: 2, label: "Tuesday", short: "Tue" },
  { value: 3, label: "Wednesday", short: "Wed" },
  { value: 4, label: "Thursday", short: "Thu" },
  { value: 5, label: "Friday", short: "Fri" },
  { value: 6, label: "Saturday", short: "Sat" },
  { value: 0, label: "Sunday", short: "Sun" },
];
const money = value => `KES ${Number(value || 0).toLocaleString()}`;

export default function DashboardAnalytics({ daily = [], heatmap = [], passMix = [] }) {
  const data = daily.map(item => ({
    day: new Date(`${item.day}T12:00:00`).toLocaleDateString(undefined, { weekday: "short", day: "numeric" }),
    revenue: Number(item.revenue),
    customers: Number(item.customers),
  }));
  const cells = new Map(heatmap.map(cell => [`${cell.weekday}-${cell.hour}`, Number(cell.revenue)]));
  const peak = Math.max(0, ...cells.values());

  return (
    <div className="dashboard-analytics">
      <Card className="panel analytics-card revenue-chart-card">
        <div className="panel-heading">
          <div><h2>Revenue and customers</h2><p>Daily revenue compared with paying customers</p></div>
          <Badge variant="secondary">Last 7 days</Badge>
        </div>
        <div className="chart-legend">
          <span><i className="legend-revenue"/>Revenue</span>
          <span><i className="legend-customers"/>Paying customers</span>
        </div>
        <ChartContainer config={chartConfig} className="revenue-customer-chart">
          <AreaChart accessibilityLayer data={data} margin={{ top: 8, right: 7, bottom: 0, left: 0 }}>
            <CartesianGrid vertical={false} stroke="#e9edf3" strokeDasharray="3 4" />
            <XAxis dataKey="day" axisLine={false} tickLine={false} tickMargin={10} />
            <YAxis yAxisId="revenue" axisLine={false} tickLine={false} tickFormatter={value => `${Math.round(value / 1000)}k`} width={42} />
            <YAxis yAxisId="customers" orientation="right" axisLine={false} tickLine={false} allowDecimals={false} width={28} />
            <Tooltip content={<ChartTooltipContent labelFormatter={label => label} formatter={(value, name) => [name === "revenue" ? money(value) : `${value} customers`, name === "revenue" ? "Revenue" : "Paying customers"]} />} />
            <defs>
              <linearGradient id="revenue-area-fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="var(--color-revenue)" stopOpacity={0.34}/><stop offset="95%" stopColor="var(--color-revenue)" stopOpacity={0.025}/></linearGradient>
              <linearGradient id="customers-area-fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="var(--color-customers)" stopOpacity={0.28}/><stop offset="95%" stopColor="var(--color-customers)" stopOpacity={0.02}/></linearGradient>
            </defs>
            <Area yAxisId="revenue" type="monotone" dataKey="revenue" stroke="var(--color-revenue)" strokeWidth={2.5} fill="url(#revenue-area-fill)" activeDot={{ r: 4 }} />
            <Area yAxisId="customers" type="monotone" dataKey="customers" stroke="var(--color-customers)" strokeWidth={2.5} fill="url(#customers-area-fill)" activeDot={{ r: 4 }} />
          </AreaChart>
        </ChartContainer>
      </Card>

      <Card className="panel analytics-card heatmap-card">
        <div className="panel-heading">
          <div><h2>Weekly revenue heatmap</h2><p>Revenue by local day and hour · last 7 days</p></div>
          <span className="heatmap-peak">Peak {money(peak)}</span>
        </div>
        <div className="heatmap-scroll">
          <div className="revenue-heatmap" role="grid" aria-label="Revenue by day and hour for the last seven days">
            <div className="heatmap-day-heading">DAY</div>
            {Array.from({ length: 24 }, (_, hour) => <span className="heatmap-hour" key={hour}>{hour % 3 === 0 ? String(hour).padStart(2, "0") : ""}</span>)}
            {week.map(day => (
              <div className="heatmap-row" role="row" key={day.value}>
                <span className="heatmap-day" title={day.label}>{day.short}</span>
                {Array.from({ length: 24 }, (_, hour) => {
                  const revenue = cells.get(`${day.value}-${hour}`) || 0;
                  const intensity = revenue === 0 ? 0 : peak ? Math.max(1, Math.ceil(Math.sqrt(revenue / peak) * 4)) : 0;
                  return <span className={`heatmap-cell heat-${intensity}`} role="gridcell" key={hour} title={`${day.label}, ${String(hour).padStart(2, "0")}:00 · ${money(revenue)}`} aria-label={`${day.label} ${String(hour).padStart(2, "0")}:00, ${money(revenue)}`} />;
                })}
              </div>
            ))}
          </div>
        </div>
        <div className="heatmap-legend"><span>Less</span>{[0, 1, 2, 3, 4].map(level => <i key={level} className={`heatmap-cell heat-${level}`} />)}<span>More</span></div>
      </Card>

      {passMix.length > 0 && <div className="pass-status-strip"><strong>Subscription status</strong>{passMix.map(item => <span className="pass-status-item" key={item.status}>{item.status}<b>{item.total}</b></span>)}</div>}
    </div>
  );
}

export function SectionSkeleton({ section }) {
  if (section === "dashboard") {
    return <div className="dashboard-skeleton" aria-label="Loading dashboard" aria-busy="true">
      <section className="kpi-grid">{Array.from({ length: 4 }, (_, index) => <Card className="kpi-card skeleton-card" key={index}><Skeleton className="h-4 w-28"/><Skeleton className="h-8 w-20"/><Skeleton className="h-3 w-36"/></Card>)}</section>
      <Card className="panel analytics-card skeleton-chart"><div className="skeleton-panel-heading"><div><Skeleton className="h-5 w-48"/><Skeleton className="h-3 w-64"/></div><Skeleton className="h-7 w-20"/></div><Skeleton className="h-64 w-full"/></Card>
      <Card className="panel analytics-card skeleton-heatmap"><div className="skeleton-panel-heading"><div><Skeleton className="h-5 w-48"/><Skeleton className="h-3 w-64"/></div></div><div className="skeleton-heatmap-scroll"><div className="skeleton-heatmap-grid"><div className="skeleton-heatmap-axis"><span>DAY</span><div>{Array.from({ length: 24 }, (_, hour) => <span key={hour}>{hour % 3 === 0 ? String(hour).padStart(2, "0") : ""}</span>)}</div></div>{week.map(day => <div className="skeleton-heatmap-row" key={day.value}><span>{day.short}</span><div>{Array.from({ length: 24 }, (_, hour) => <Skeleton key={hour} className="heatmap-skeleton-cell"/>)}</div></div>)}</div></div></Card>
      <div className="pass-status-strip skeleton-pass-status"><Skeleton className="h-4 w-36"/>{Array.from({ length: 3 }, (_, index) => <Skeleton className="h-4 w-24" key={index}/>)}</div>
      <div className="secondary-stats skeleton-secondary-stats">{Array.from({ length: 3 }, (_, index) => <Card key={index}><Skeleton className="h-3 w-28"/><Skeleton className="h-6 w-20"/></Card>)}</div>
      <TableSkeleton/>
    </div>;
  }
  if (section === "settings") return <div className="settings-layout settings-skeleton" aria-busy="true">{Array.from({ length: 4 }, (_, index) => <Card className="panel settings-panel" key={index}><Skeleton className="h-5 w-52"/><Skeleton className="h-3 w-72"/><Skeleton className="h-11 w-full"/><Skeleton className="h-11 w-full"/></Card>)}<Card className="panel maintenance-panel"><Skeleton className="h-5 w-60"/><Skeleton className="h-3 w-80"/><Skeleton className="h-32 w-full"/></Card></div>;
  if (section === "packages") return <div className="packages-skeleton" aria-busy="true"><Card className="panel skeleton-chart"><Skeleton className="h-5 w-48"/><Skeleton className="h-48 w-full"/></Card><TableSkeleton/></div>;
  return <TableSkeleton/>;
}

function TableSkeleton() {
  return <Card className="panel table-skeleton" aria-label="Loading table" aria-busy="true"><div className="skeleton-panel-heading"><Skeleton className="h-5 w-44"/><Skeleton className="h-9 w-60"/></div>{Array.from({ length: 7 }, (_, row) => <div className="skeleton-table-row" key={row}>{Array.from({ length: 5 }, (_, col) => <Skeleton className="h-4 w-full" key={col}/>)}</div>)}</Card>;
}
