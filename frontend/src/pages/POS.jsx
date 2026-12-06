import { useEffect, useState } from "react";
import { api, err, kes, dt } from "../api";
import { useAuth } from "../auth";
import { Card, Btn, Input, Msg, Title, inp } from "../ui";
const METHODS = [["cash", "Cash"], ["mpesa", "M-Pesa"], ["card", "Card"], ["wallet", "Wallet"]];
export default function POS() {
  const { can } = useAuth(), [svc, setSvc] = useState([]), [prod, setProd] = useState([]), [staff, setStaff] = useState([]), [q, setQ] = useState(""), [cl, setCl] = useState([]),
    [client, setClient] = useState(""), [bal, setBal] = useState(null), [cart, setCart] = useState([]), [disc, setDisc] = useState(""), [pay, setPay] = useState({}), [ref, setRef] = useState(""), [m, setM] = useState(), [rc, setRc] = useState(), [hist, setHist] = useState([]);
  const loadHist = () => api.get("/sales").then(r => setHist(r.data)).catch(() => {});
  useEffect(() => { api.get("/services").then(r => setSvc(r.data.filter(s => s.is_active))); api.get("/products").then(r => setProd(r.data)).catch(() => {}); api.get("/staff").then(r => setStaff(r.data.filter(s => s.is_active))).catch(() => {}); loadHist(); }, []);
  useEffect(() => { api.get("/clients", { params: { q } }).then(r => setCl(r.data)); }, [q]);
  useEffect(() => { setBal(null); if (client) api.get(`/clients/${client}/wallet`).then(r => setBal(r.data.balance)).catch(() => {}); }, [client]);
  const subtotal = cart.reduce((a, i) => a + i.price * i.qty, 0), total = Math.max(0, subtotal - (+disc || 0)), paid = Object.values(pay).reduce((a, v) => a + (+v || 0), 0), left = Math.round((total - paid) * 100) / 100;
  const add = (type, o) => setCart([...cart, { key: Math.random(), type, id: o.id, name: o.name, price: +o.price, qty: 1, staff_id: "" }]);
  const upd = (key, patch) => setCart(cart.map(i => i.key === key ? { ...i, ...patch } : i));
  const charge = async () => {
    try {
      const r = await api.post("/pos/sales", { client_id: client ? +client : null, discount: disc || "0",
        items: cart.map(i => ({ [i.type + "_id"]: i.id, qty: i.qty, staff_id: i.type === "service" && i.staff_id ? +i.staff_id : null })),
        payments: METHODS.filter(([k]) => +pay[k] > 0).map(([k]) => ({ method: k, amount: pay[k], reference: k === "mpesa" && ref ? ref : null })) });
      setRc(r.data); setCart([]); setPay({}); setDisc(""); setRef(""); setM(undefined); loadHist(); if (client) setClient(c => c);
    } catch (x) { setM({ text: err(x) }); }
  };
  const reprint = async id => setRc((await api.get(`/pos/sales/${id}/receipt`)).data);
  if (rc) return <div className="max-w-sm mx-auto"><Card className="font-mono text-sm space-y-1" >
    <img src="/logo.png" alt="Talehu Beauty Parlour" className="w-32 mx-auto bg-white rounded" /><p className="text-center">Receipt {rc.receipt_no}<br />{dt(rc.date)}</p><hr />
    {rc.items.map((i, n) => <div key={n} className="flex justify-between"><span>{i.qty} × {i.description}</span><span>{kes(i.unit_price * i.qty)}</span></div>)}<hr />
    <div className="flex justify-between"><span>Subtotal</span><span>{kes(rc.subtotal)}</span></div><div className="flex justify-between"><span>Discount</span><span>-{kes(rc.discount)}</span></div>
    <div className="flex justify-between font-bold"><span>TOTAL</span><span>{kes(rc.total)}</span></div><hr />
    {rc.payments.map((p, n) => <div key={n} className="flex justify-between"><span>{p.method}{p.reference ? ` (${p.reference})` : ""}</span><span>{kes(p.amount)}</span></div>)}
    <p className="text-center pt-2">Thank you!</p></Card>
    <div className="no-print flex gap-2 mt-3"><Btn onClick={() => window.print()}>Print</Btn><Btn variant="ghost" onClick={() => setRc(undefined)}>New sale</Btn></div></div>;
  return <div className="space-y-4"><Title>Point of sale</Title>
    <div className="grid lg:grid-cols-2 gap-4">
      <Card><h2 className="font-medium mb-2">Services</h2><div className="flex flex-wrap gap-2 mb-4">{svc.map(s => <Btn key={s.id} variant="ghost" onClick={() => add("service", s)}>{s.name} · {kes(s.price)}</Btn>)}</div>
        <h2 className="font-medium mb-2">Products</h2><div className="flex flex-wrap gap-2">{prod.map(p => <Btn key={p.id} variant="ghost" disabled={p.stock < 1} onClick={() => add("product", p)}>{p.name} · {kes(p.price)} ({p.stock})</Btn>)}</div></Card>
      <Card className="space-y-3">
        <div className="grid grid-cols-2 gap-2"><Input placeholder="Find client" aria-label="Find client" value={q} onChange={e => setQ(e.target.value)} />
          <select aria-label="Client" className={inp} value={client} onChange={e => setClient(e.target.value)}><option value="">Walk-in</option>{cl.map(c => <option key={c.id} value={c.id}>{c.full_name}</option>)}</select></div>
        {bal !== null && <p className="text-sm">Wallet balance: <b>{kes(bal)}</b></p>}
        {cart.map(i => <div key={i.key} className="flex flex-wrap gap-2 items-center text-sm"><span className="flex-1">{i.name}</span>
          {i.type === "service" && <select aria-label="Stylist" className={inp + " !w-32"} value={i.staff_id} onChange={e => upd(i.key, { staff_id: e.target.value })}><option value="">Stylist</option>{staff.map(s => <option key={s.id} value={s.id}>{s.full_name}</option>)}</select>}
          <Input aria-label="Quantity" className="!w-16" type="number" min="1" value={i.qty} onChange={e => upd(i.key, { qty: Math.max(1, +e.target.value || 1) })} /><span className="w-24 text-right">{kes(i.price * i.qty)}</span>
          <button aria-label="Remove" onClick={() => setCart(cart.filter(x => x.key !== i.key))}>✕</button></div>)}
        {!cart.length && <p className="text-sm text-neutral-500">Tap a service or product to add it.</p>}
        {can("pos.discount") && <label className="text-sm block">Discount (KES)<Input type="number" min="0" value={disc} onChange={e => setDisc(e.target.value)} /></label>}
        <p className="text-xl font-semibold flex justify-between"><span>Total</span><span>{kes(total)}</span></p>
        <div className="grid grid-cols-2 gap-2">{METHODS.map(([k, l]) => <label key={k} className="text-sm">{l}<Input type="number" min="0" value={pay[k] ?? ""} onChange={e => setPay({ ...pay, [k]: e.target.value })} /></label>)}</div>
        <Input placeholder="M-Pesa code (optional)" aria-label="M-Pesa code" value={ref} onChange={e => setRef(e.target.value)} />
        <div className="flex items-center gap-2"><Btn variant="ghost" onClick={() => setPay({ ...pay, cash: String((+pay.cash || 0) + left) })} disabled={left <= 0}>Put {kes(left > 0 ? left : 0)} on cash</Btn>
          <span className={`text-sm ${left === 0 ? "text-green-600" : "text-red-600"}`}>{left === 0 ? "Payments match" : `Remaining ${kes(left)}`}</span></div>
        <Btn className="w-full" disabled={!cart.length || left !== 0} onClick={charge}>Charge {kes(total)}</Btn><Msg m={m} /></Card></div>
    <Card><h2 className="font-medium mb-2">Today's transactions</h2>{hist.map(h => <div key={h.id} className="flex justify-between text-sm py-1 border-t border-neutral-200 dark:border-blue-950"><span>{h.receipt_no} · {dt(h.created_at)}</span><span>{kes(h.total)} <button className="underline ml-2" onClick={() => reprint(h.id)}>Receipt</button></span></div>)}{!hist.length && <p className="text-sm text-neutral-500">No sales yet today.</p>}</Card></div>;
}
