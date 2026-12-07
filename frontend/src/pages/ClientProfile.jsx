import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { api, err, kes, dt } from "../api";
import { useAuth } from "../auth";
import { Card, Btn, Input, Msg, Table, Title, inp } from "../ui";
export default function ClientProfile() {
  const { id } = useParams(), { can } = useAuth(), [p, setP] = useState(), [w, setW] = useState(), [f, setF] = useState({ kind: "deposit", amount: "", note: "" }), [m, setM] = useState();
  const load = () => { api.get(`/clients/${id}`).then(r => setP(r.data)); api.get(`/clients/${id}/wallet`).then(r => setW(r.data)).catch(() => {}); };
  useEffect(load, [id]);
  const op = async e => { e.preventDefault(); try { await api.post(`/clients/${id}/wallet`, { ...f, amount: f.amount }); setF({ ...f, amount: "", note: "" }); setM({ ok: 1, text: "Wallet updated" }); load(); } catch (x) { setM({ text: err(x) }); } };
  if (!p) return <p>Loading…</p>;
  return <div className="space-y-4 rounded-2xl p-4 md:p-6 bg-cover bg-top" style={{ backgroundImage: "linear-gradient(var(--veil),var(--veil)), url(/clients-bg.jpg)" }}><div className="inline-block bg-white dark:bg-navy rounded-xl px-4 pt-2"><Link to="/clients" className="text-sm underline">← Clients</Link><Title>{p.client.full_name}</Title></div>
    <Card><p>{p.client.phone} {p.client.email && `· ${p.client.email}`}</p>{p.client.notes && <p className="text-sm text-neutral-500">{p.client.notes}</p>}
      <p className="mt-2 text-sm text-neutral-500">Wallet balance</p><p className="text-3xl font-semibold">{kes(p.wallet_balance)}</p></Card>
    {can("wallet.write") && <Card><form onSubmit={op} className="grid sm:grid-cols-4 gap-3 items-end">
      <label className="text-sm">Action<select className={inp} value={f.kind} onChange={e => setF({ ...f, kind: e.target.value })}><option value="deposit">Deposit</option><option value="deduct">Deduct</option><option value="refund">Refund</option></select></label>
      <label className="text-sm">Amount (KES)<Input type="number" min="1" step="0.01" required value={f.amount} onChange={e => setF({ ...f, amount: e.target.value })} /></label>
      <label className="text-sm">Note<Input value={f.note} onChange={e => setF({ ...f, note: e.target.value })} /></label><Btn type="submit">Post</Btn></form><Msg m={m} /></Card>}
    {w && <Card><h2 className="font-medium mb-2">Wallet ledger (read-only)</h2><Table cols={[{ label: "Date", render: r => dt(r.created_at) }, { label: "Type", k: "kind" }, { label: "Amount", render: r => kes(r.amount) }, { label: "Balance after", render: r => kes(r.balance_after) }, { label: "Reference", k: "reference" }, { label: "Note", k: "note" }]} rows={w.transactions} /></Card>}
    <Card><h2 className="font-medium mb-2">Appointments</h2><Table cols={[{ label: "When", render: r => dt(r.start_at) }, { label: "Status", k: "status" }]} rows={p.appointments} /></Card>
    <Card><h2 className="font-medium mb-2">Purchases</h2><Table cols={[{ label: "Receipt", k: "receipt_no" }, { label: "Date", render: r => dt(r.created_at) }, { label: "Total", render: r => kes(r.total) }]} rows={p.purchases} /></Card></div>;
}
