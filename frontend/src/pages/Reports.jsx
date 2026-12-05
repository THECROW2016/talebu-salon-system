import { useEffect, useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import { api, kes } from "../api";
import { Card, Input, Table, Title, inp } from "../ui";
export default function Reports() {
  const [period, setPeriod] = useState("daily"), [day, setDay] = useState(new Date().toLocaleDateString("en-CA", { timeZone: "Africa/Nairobi" })), [s, setS] = useState(), [c, setC] = useState([]), [p, setP] = useState([]), [ps, setPs] = useState([]);
  useEffect(() => { const params = { period, day };
    api.get("/reports/summary", { params }).then(r => setS(r.data)); api.get("/staff/reports/commissions", { params }).then(r => setC(r.data)); api.get("/staff/reports/performance", { params }).then(r => setP(r.data)); api.get("/reports/product-sales", { params }).then(r => setPs(r.data)); }, [period, day]);
  const pm = s ? Object.entries(s.by_payment_method).map(([k, v]) => ({ method: k, amount: v })) : [];
  const pl = s ? [["Income (sales)", s.revenue], ["Cost of goods sold", -s.cost_of_goods], ["Staff commissions", -s.commissions], ["Expenses", -s.expenses], ["Net profit", s.profit]] : [];
  return <div className="space-y-4"><Title>Financial reports</Title>
    <div className="flex gap-2 max-w-md"><select aria-label="Period" className={inp} value={period} onChange={e => setPeriod(e.target.value)}><option value="daily">Daily</option><option value="weekly">Weekly</option><option value="monthly">Monthly</option></select><Input type="date" aria-label="Date" value={day} onChange={e => setDay(e.target.value)} /></div>
    {s && <><Card><h2 className="font-medium mb-2">Profit and loss</h2><Table cols={[{ label: "Line", render: r => r[0] }, { label: "Amount", render: r => <b className={r[0] === "Net profit" ? (r[1] < 0 ? "text-red-600" : "text-green-600") : ""}>{kes(r[1])}</b> }]} rows={pl.map((r, i) => ({ id: i, ...r }))} /></Card>
      <Card><h2 className="font-medium mb-2">Income by payment method</h2><div className="h-48"><ResponsiveContainer><BarChart data={pm}><XAxis dataKey="method" /><YAxis /><Tooltip formatter={v => kes(v)} /><Bar dataKey="amount" fill="#FD4D01" /></BarChart></ResponsiveContainer></div></Card></>}
    <Card><h2 className="font-medium mb-2">Staff commissions</h2><Table rows={c} cols={[{ label: "Staff", k: "name" }, { label: "Commission", render: r => kes(r.commission) }]} /></Card>
    <Card><h2 className="font-medium mb-2">Staff performance</h2><Table rows={p} cols={[{ label: "Staff", k: "name" }, { label: "Services done", k: "services_done" }, { label: "Revenue", render: r => kes(r.revenue) }]} /></Card>
    <Card><h2 className="font-medium mb-2">Product sales</h2><Table rows={ps} cols={[{ label: "Product", k: "name" }, { label: "Units sold", k: "units" }, { label: "Revenue", render: r => kes(r.revenue) }]} /></Card></div>;
}
