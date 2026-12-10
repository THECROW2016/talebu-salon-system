import { useCallback, useEffect, useState } from "react";
import { api, err, kes } from "../api";
import { Card, Btn, Input, Msg, Table, inp } from "../ui";
import { Modal, Kpi, HBar, delta, pct, todayEAT, shiftMonth, monthLabel, dayOf, isoAt, downloadCsv } from "../lib";
const N = x => Number(x || 0);

export default function Expenses() {
  const thisMonth = todayEAT().slice(0, 7);
  const [month, setMonth] = useState(thisMonth), [rows, setRows] = useState([]), [prev, setPrev] = useState([]), [meta, setMeta] = useState({ categories: [], methods: [], budgets: {} }),
    [q, setQ] = useState(""), [cat, setCat] = useState(""), [modal, setModal] = useState(null), [bud, setBud] = useState(null), [ask, setAsk] = useState(null), [m, setM] = useState();
  const load = useCallback(() => {
    api.get("/expenses", { params: { period: "monthly", day: month + "-01" } }).then(r => setRows(r.data)).catch(e => setM({ text: err(e) }));
    api.get("/expenses", { params: { period: "monthly", day: shiftMonth(month, -1) + "-01" } }).then(r => setPrev(r.data)).catch(() => setPrev([]));
  }, [month]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { api.get("/expenses/meta").then(r => setMeta(r.data)).catch(() => {}); }, []);
  const total = rows.reduce((t, x) => t + N(x.amount), 0), ptotal = prev.reduce((t, x) => t + N(x.amount), 0), budgetTotal = Object.values(meta.budgets).reduce((t, v) => t + N(v), 0);
  const days = month === thisMonth ? +todayEAT().slice(8) : new Date(+month.slice(0, 4), +month.slice(5), 0).getDate();
  const byCat = meta.categories.map(k => [k, rows.filter(x => x.category === k).reduce((t, x) => t + N(x.amount), 0)]).sort((x, y) => y[1] - x[1]);
  const shown = rows.filter(x => (!cat || x.category === cat) && (!q || `${x.description || ""} ${x.category}`.toLowerCase().includes(q.toLowerCase())));
  const remove = async x => { if (ask !== x.id) { setAsk(x.id); setTimeout(() => setAsk(a => a === x.id ? null : a), 3000); return; } try { await api.delete(`/expenses/${x.id}`); setAsk(null); setM({ ok: 1, text: "Expense deleted" }); load(); } catch (e) { setM({ text: err(e) }); } };
  return <div className="space-y-4">
    <div className="flex flex-wrap items-center justify-between gap-3"><div><h1 className="text-2xl font-semibold">Expenses</h1><p className="text-sm text-neutral-500">Rent, bills, salaries and other running costs. Stock purchases are recorded under Inventory.</p></div>
      <div className="flex flex-wrap items-center gap-2"><Btn variant="ghost" aria-label="Previous month" onClick={() => setMonth(shiftMonth(month, -1))}>‹</Btn><strong className="min-w-[130px] text-center">{monthLabel(month)}</strong>
        <Btn variant="ghost" aria-label="Next month" disabled={month >= thisMonth} onClick={() => setMonth(shiftMonth(month, 1))}>›</Btn><Btn variant="ghost" onClick={() => downloadCsv(`expenses-${month}.csv`, [["Date", "Category", "Description", "Paid by", "Amount (KES)"], ...rows.map(x => [dayOf(x.incurred_on), x.category, x.description, x.method, x.amount])])}>Export CSV</Btn>
        <Btn onClick={() => setModal({})}>+ Add expense</Btn></div></div>
    <div className="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-5 gap-3"><Kpi label="Total this month" value={kes(total)} {...delta(total, ptotal, true)} /><Kpi label="Entries" value={rows.length} sub="recorded" /><Kpi label="Daily average" value={kes(total / days)} sub={`over ${days} days`} />
      <Kpi label="Biggest cost" value={byCat[0]?.[1] ? byCat[0][0] : "-"} sub={byCat[0]?.[1] ? kes(byCat[0][1]) : "nothing yet"} /><Kpi label="Budget used" value={pct(total, budgetTotal) + "%"} sub={`of ${kes(budgetTotal)}`} /></div>
    <div className="grid lg:grid-cols-2 gap-4"><Card><h2 className="font-semibold mb-1">By category</h2>{total ? byCat.filter(c => c[1] > 0).map(([k, v]) => <HBar key={k} label={k} value={v} max={byCat[0][1]} right={kes(v)} />) : <p className="text-sm text-neutral-500">No expenses this month.</p>}</Card>
      <Card><div className="flex justify-between items-center"><h2 className="font-semibold mb-1">Monthly budget</h2><Btn variant="ghost" onClick={() => setBud({ ...meta.budgets })}>Edit budgets</Btn></div>
        {byCat.map(([k, v]) => { const b = N(meta.budgets[k]), u = b ? v / b : 0; return <HBar key={k} label={k} value={v} max={b || 1} tone={u > 1 ? "bg-red-600" : u >= .75 ? "bg-amber-500" : "bg-emerald-500"} right={<span className={u > 1 ? "text-red-600" : ""}>{kes(v)} / {kes(b)}{u > 1 ? " over" : ""}</span>} />; })}</Card></div>
    <Card><div className="flex flex-wrap gap-2 mb-3"><div className="w-56"><Input placeholder="Search description" aria-label="Search expenses" value={q} onChange={e => setQ(e.target.value)} /></div>
      <select aria-label="Filter by category" className={inp + " !w-auto"} value={cat} onChange={e => setCat(e.target.value)}><option value="">All categories</option>{meta.categories.map(k => <option key={k}>{k}</option>)}</select></div><Msg m={m} />
      <Table rows={shown} cols={[{ label: "Date", render: x => dayOf(x.incurred_on) }, { label: "Category", k: "category" }, { label: "Description", k: "description" }, { label: "Paid by", k: "method" }, { label: "Amount", render: x => kes(x.amount) },
        { label: "", render: x => <span className="flex gap-1"><Btn variant="ghost" className="!px-2 !py-1" onClick={() => setModal(x)}>Edit</Btn><Btn variant="ghost" className="!px-2 !py-1" onClick={() => remove(x)}>{ask === x.id ? "Confirm delete" : "Delete"}</Btn></span> }]} /></Card>
    {modal && <ExpenseForm init={modal} meta={meta} onClose={() => setModal(null)} onSaved={mo => { setModal(null); setM({ ok: 1, text: "Expense saved" }); mo === month ? load() : setMonth(mo); }} />}
    {bud && <Modal title="Monthly budgets (KES)" onClose={() => setBud(null)}><form className="grid sm:grid-cols-2 gap-3" onSubmit={async e => { e.preventDefault(); try { const r = await api.put("/expenses/budgets", Object.fromEntries(Object.entries(bud).map(([k, v]) => [k, Number(v)]))); setMeta({ ...meta, budgets: r.data }); setBud(null); } catch (x) { setM({ text: err(x) }); } }}>
      {meta.categories.map(k => <label key={k} className="text-sm">{k}<Input type="number" min="0" value={bud[k] ?? 0} onChange={e => setBud({ ...bud, [k]: e.target.value })} /></label>)}<div className="flex gap-2 sm:col-span-2"><Btn type="submit">Save budgets</Btn><Btn type="button" variant="ghost" onClick={() => setBud(null)}>Cancel</Btn></div></form></Modal>}</div>;
}

function ExpenseForm({ init, meta, onClose, onSaved }) {
  const edit = !!init.id, today = todayEAT();
  const [f, setF] = useState({ category: init.category || "Rent", amount: init.amount ?? "", date: init.incurred_on ? dayOf(init.incurred_on) : today, method: init.method || "Cash", description: init.description || "" }), [m, setM] = useState();
  const go = async e => { e.preventDefault(); const amount = Number(f.amount);
    if (!(amount > 0) || amount > 1e7) return setM({ text: "Enter an amount between 1 and 10,000,000." }); if (f.date > today) return setM({ text: "The date cannot be in the future." });
    const same = edit && dayOf(init.incurred_on) === f.date, when = same ? init.incurred_on : f.date === today ? new Date(Date.now() - 60000).toISOString() : isoAt(f.date, "12:00");
    const body = { category: f.category, amount, description: f.description.trim() || null, method: f.method, incurred_on: when };
    try { edit ? await api.put(`/expenses/${init.id}`, body) : await api.post("/expenses", body); onSaved(f.date.slice(0, 7)); } catch (x) { setM({ text: err(x) }); } };
  return <Modal title={edit ? "Edit expense" : "Add expense"} onClose={onClose}><form onSubmit={go} className="space-y-3"><div className="grid sm:grid-cols-2 gap-3">
    <label className="text-sm">Category<select className={inp} value={f.category} onChange={e => setF({ ...f, category: e.target.value })}>{meta.categories.map(k => <option key={k}>{k}</option>)}</select></label>
    <label className="text-sm">Amount (KES)<Input type="number" min="1" step="0.01" required value={f.amount} onChange={e => setF({ ...f, amount: e.target.value })} /></label>
    <label className="text-sm">Date<Input type="date" required max={today} value={f.date} onChange={e => setF({ ...f, date: e.target.value })} /></label>
    <label className="text-sm">Paid by<select className={inp} value={f.method} onChange={e => setF({ ...f, method: e.target.value })}>{meta.methods.map(k => <option key={k}>{k}</option>)}</select></label></div>
    <label className="text-sm block">Description<Input maxLength={80} value={f.description} onChange={e => setF({ ...f, description: e.target.value })} /></label>
    <div className="flex gap-2"><Btn type="submit">Save expense</Btn><Btn type="button" variant="ghost" onClick={onClose}>Cancel</Btn></div><Msg m={m} /></form></Modal>;
}
