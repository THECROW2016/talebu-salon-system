import { useEffect, useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, Legend, ResponsiveContainer } from "recharts";
import { api, kes } from "../api";
import { Card, Title } from "../ui";
export default function Dashboard() {
  const [d, setD] = useState(), [t, setT] = useState([]);
  useEffect(() => { api.get("/reports/dashboard").then(r => setD(r.data)); api.get("/reports/trend").then(r => setT(r.data.map(x => ({ ...x, day: x.date.slice(5) })))); }, []);
  if (!d) return <p>Loading…</p>;
  const cards = [["Revenue today", kes(d.revenue)], ["Expenses today", kes(d.expenses)], ["Profit today", kes(d.profit)], ["Appointments today", d.appointments_today], ["Low-stock items", d.low_stock_items], ["Clients", d.clients]];
  return <div className="rounded-2xl p-4 md:p-6 bg-cover" style={{ backgroundImage: "linear-gradient(180deg,rgba(11,20,87,.55) 0%,rgba(11,20,87,.18) 45%,rgba(6,11,46,.7) 100%), url(/dashboard-bg.jpg)", backgroundPosition: "center 30%" }}><div className="inline-block bg-white dark:bg-navy rounded-xl px-4 pt-3"><Title>Dashboard</Title></div>
    <div className="grid grid-cols-2 lg:grid-cols-3 gap-3 mb-4">{cards.map(([l, v]) => <Card key={l}><div className="text-sm text-neutral-500">{l}</div><div className="text-2xl font-semibold">{v}</div></Card>)}</div>
    <Card><h2 className="font-medium mb-2">Last 7 days</h2><div className="h-64"><ResponsiveContainer><BarChart data={t}><XAxis dataKey="day" /><YAxis /><Tooltip formatter={v => kes(v)} /><Legend />
      <Bar dataKey="revenue" fill="#FD4D01" name="Revenue" /><Bar dataKey="expenses" fill="#0026AF" name="Expenses" /></BarChart></ResponsiveContainer></div></Card></div>;
}
