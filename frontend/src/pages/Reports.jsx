import { useEffect, useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, Legend, ResponsiveContainer } from "recharts";
import { api, kes } from "../api";
import { Card, Btn, Input, Table } from "../ui";
import { Seg, Kpi, HBar, delta, pct, todayEAT, addDays, weekday, shiftMonth, shortDate, downloadCsv, DAYS } from "../lib";
const rngOf = (p, d) => { if (p === "daily") return [d, d]; if (p === "weekly") { const s = addDays(d, -((weekday(d) + 6) % 7)); return [s, addDays(s, 6)]; } const m = d.slice(0, 7); return [m + "-01", addDays(shiftMonth(m, 1) + "-01", -1)]; };
const stepOf = (p, d, n) => p === "daily" ? addDays(d, n) : p === "weekly" ? addDays(d, 7 * n) : shiftMonth(d.slice(0, 7), n) + "-01";
const N = x => Number(x || 0);
const METHOD = { cash: "Cash", mpesa: "M-Pesa", card: "Card", wallet: "Wallet" };

export default function Reports() {
  const [period, setPeriod] = useState("monthly"), [day, setDay] = useState(todayEAT()), [d, setD] = useState(null);
  const [a, b] = rngOf(period, day), today = todayEAT();
  useEffect(() => {
    let off = false; const params = { period, day }, g = (u, p) => api.get(u, { params: p }).then(r => r.data).catch(() => null);
    Promise.all([g("/reports/summary", params), g("/reports/summary", { period, day: stepOf(period, day, -1) }), g("/reports/series", { start: period === "daily" ? addDays(day, -6) : a, end: b }), g("/staff/reports/performance", params),
      g("/staff/reports/commissions", params), g("/reports/services", params), g("/reports/product-sales", params), g("/expenses", params)])
      .then(([cur, prev, series, perf, comm, svc, prod, exps]) => !off && setD({ cur, prev, series: series || [], perf: perf || [], comm: comm || [], svc: svc || [], prod: prod || [], exps: exps || [] }));
    return () => { off = true; };
  }, [period, day]); // eslint-disable-line
  if (!d || !d.cur) return <p>Loading…</p>;
  const { cur, prev } = d, rev = N(cur.revenue), cogs = N(cur.cost_of_goods), com = N(cur.commissions), exp = N(cur.expenses), net = N(cur.profit), n = cur.sales_count || 0, pn = prev?.sales_count || 0;
  const nextStart = rngOf(period, stepOf(period, day, 1))[0], canNext = nextStart <= today;
  const chart = d.series.map(x => ({ label: period === "monthly" ? x.date.slice(8) : DAYS[weekday(x.date)], Revenue: N(x.revenue), Expenses: N(x.expenses) }));
  const pl = [["Income (sales)", rev], ["Cost of goods sold", -cogs], ["Gross profit", rev - cogs], ["Staff commissions", -com], ["Operating expenses", -exp], ["Net profit", net]];
  const pm = Object.entries(cur.by_payment_method || {}).map(([k, v]) => [METHOD[k] || k, N(v)]).sort((x, y) => y[1] - x[1]);
  const cats = Object.entries(d.exps.reduce((o, e) => (o[e.category] = (o[e.category] || 0) + N(e.amount), o), {})).sort((x, y) => y[1] - x[1]);
  const staff = d.perf.map(p => ({ ...p, c: N(d.comm.find(c => c.staff_id === p.staff_id)?.commission) }));
  const label = a === b ? shortDate(a) : `${shortDate(a)} - ${shortDate(b)}`;
  const exportCsv = () => downloadCsv(`report-${period}-${day}.csv`, [["Line", "Amount (KES)"], ["Revenue", rev], ["Cost of goods sold", cogs], ["Staff commissions", com], ["Operating expenses", exp], ["Net profit", net], ["Sales", n], [], ["Payment method", "Amount"], ...pm, [], ["Staff", "Services", "Revenue", "Commission"], ...staff.map(s => [s.name, s.services_done, N(s.revenue), s.c])]);
  return <div className="space-y-4">
    <div className="flex flex-wrap items-center justify-between gap-3"><div><h1 className="text-2xl font-semibold">Reports</h1><p className="text-sm text-neutral-500">{label}</p></div>
      <div className="flex flex-wrap items-center gap-2 no-print"><Seg value={period} onChange={setPeriod} options={[["daily", "Daily"], ["weekly", "Weekly"], ["monthly", "Monthly"]]} />
        <Btn variant="ghost" aria-label="Previous period" onClick={() => setDay(stepOf(period, day, -1))}>‹</Btn><div className="w-40"><Input type="date" aria-label="Date" max={today} value={day} onChange={e => e.target.value && setDay(e.target.value > today ? today : e.target.value)} /></div>
        <Btn variant="ghost" aria-label="Next period" disabled={!canNext} onClick={() => setDay(stepOf(period, day, 1))}>›</Btn><Btn variant="ghost" onClick={exportCsv}>Export CSV</Btn><Btn variant="ghost" onClick={() => window.print()}>Print</Btn></div></div>
    <div className="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-6 gap-3"><Kpi label="Revenue" value={kes(rev)} {...delta(rev, N(prev?.revenue))} /><Kpi label="Expenses" value={kes(exp)} {...delta(exp, N(prev?.expenses), true)} /><Kpi label="Net profit" value={kes(net)} bad={net < 0} {...delta(net, N(prev?.profit))} />
      <Kpi label="Profit margin" value={pct(net, rev) + "%"} sub="of revenue" /><Kpi label="Sales" value={n} {...delta(n, pn)} /><Kpi label="Average sale" value={kes(Math.round(n ? rev / n : 0))} sub="per sale" /></div>
    <div className="grid lg:grid-cols-2 gap-4">
      <Card><h2 className="font-semibold mb-2">Revenue and expenses{period === "daily" ? " (last 7 days)" : ""}</h2><div className="h-64"><ResponsiveContainer><BarChart data={chart}><XAxis dataKey="label" /><YAxis tickFormatter={v => v >= 1000 ? v / 1000 + "k" : v} /><Tooltip formatter={v => kes(v)} /><Legend /><Bar dataKey="Revenue" fill="#FD4D01" /><Bar dataKey="Expenses" fill="#0026AF" /></BarChart></ResponsiveContainer></div></Card>
      <Card><h2 className="font-semibold mb-2">Profit and loss</h2><Table rows={pl.map((r, i) => ({ id: i, r }))} cols={[{ label: "Line", render: x => ["Gross profit", "Net profit"].includes(x.r[0]) ? <b>{x.r[0]}</b> : x.r[0] }, { label: "Amount", render: x => <span className={x.r[0] === "Net profit" && x.r[1] < 0 ? "text-red-600" : ""}>{kes(x.r[1])}</span> }, { label: "% of revenue", render: x => pct(x.r[1], rev) + "%" }]} /></Card></div>
    <div className="grid lg:grid-cols-2 gap-4">
      <Card><h2 className="font-semibold mb-1">Income by payment method</h2>{pm.length ? pm.map(([k, v]) => <HBar key={k} label={`${k} ${pct(v, rev)}%`} value={v} max={pm[0][1]} right={kes(v)} />) : <p className="text-sm text-neutral-500">No sales in this period.</p>}</Card>
      <Card><h2 className="font-semibold mb-1">Expenses by category</h2>{cats.length ? cats.map(([k, v]) => <HBar key={k} label={k} value={v} max={cats[0][1]} tone="bg-royal" right={kes(v)} />) : <p className="text-sm text-neutral-500">No expenses in this period.</p>}</Card></div>
    <div className="grid lg:grid-cols-2 gap-4">
      <Card><h2 className="font-semibold mb-2">Top services</h2><Table rows={d.svc.slice(0, 6).map(s => ({ id: s.service_id, ...s }))} cols={[{ label: "Service", k: "name" }, { label: "Done", k: "count" }, { label: "Revenue", render: r => kes(r.revenue) }]} /></Card>
      <Card><h2 className="font-semibold mb-2">Product sales</h2><Table rows={d.prod.map(s => ({ id: s.product_id, ...s }))} cols={[{ label: "Product", k: "name" }, { label: "Units", k: "units" }, { label: "Revenue", render: r => kes(r.revenue) }]} /></Card></div>
    <Card><h2 className="font-semibold mb-2">Staff performance and commission</h2><Table rows={staff.map(s => ({ id: s.staff_id, ...s }))} cols={[{ label: "Staff", k: "name" }, { label: "Services", k: "services_done" }, { label: "Revenue", render: r => kes(r.revenue) }, { label: "Commission", render: r => kes(r.c) }]} />
      {staff.length > 0 && <p className="text-sm mt-2 text-neutral-500">Total commission {kes(staff.reduce((t, s) => t + s.c, 0))}</p>}</Card></div>;
}
