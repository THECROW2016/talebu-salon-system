import { useCallback, useEffect, useRef, useState } from "react";
import { api, err, kes } from "../api";
import { useAuth } from "../auth";
import { Card, Btn, Input, Msg, inp } from "../ui";
import { Modal, Chip, Kpi, Hero, todayEAT, addDays, minOf, hm, tmin, isoAt, longDate } from "../lib";
const H0 = 8, H1 = 20, HP = 56;
const LABEL = { booked: "Booked", completed: "Completed", cancelled: "Cancelled", no_show: "No-show" };
const TONE = { booked: "border-brand bg-brand/20", completed: "border-emerald-500 bg-emerald-500/20", cancelled: "border-neutral-400 bg-neutral-400/20 opacity-60 line-through", no_show: "border-amber-500 bg-amber-500/20" };

function Booking({ staff, svc, init, onClose, onDone }) {
  const [q, setQ] = useState(""), [clients, setClients] = useState([]), [f, setF] = useState({ client_id: "", staff_id: init.staff || "", date: init.date, time: hm(init.min || 600), service_ids: [] }), [m, setM] = useState();
  useEffect(() => { api.get("/clients", { params: { q } }).then(r => setClients(r.data)).catch(() => {}); }, [q]);
  const dur = svc.filter(s => f.service_ids.includes(s.id)).reduce((a, s) => a + s.duration_min, 0);
  const tog = id => setF({ ...f, service_ids: f.service_ids.includes(id) ? f.service_ids.filter(x => x !== id) : [...f.service_ids, id] });
  const go = async e => { e.preventDefault(); try { await api.post("/appointments", { client_id: +f.client_id, staff_id: +f.staff_id, service_ids: f.service_ids, start_at: isoAt(f.date, f.time) }); onDone(f.date); } catch (x) { setM({ text: err(x) }); } };
  return <Modal title="New appointment" onClose={onClose}><form onSubmit={go} className="space-y-3">
    <div className="grid sm:grid-cols-2 gap-3">
      <label className="text-sm">Find client<Input placeholder="Name or phone" value={q} onChange={e => setQ(e.target.value)} /></label>
      <label className="text-sm">Client<select required className={inp} value={f.client_id} onChange={e => setF({ ...f, client_id: e.target.value })}><option value="">Select…</option>{clients.map(c => <option key={c.id} value={c.id}>{c.full_name} · {c.phone}</option>)}</select></label>
      <label className="text-sm">Stylist<select required className={inp} value={f.staff_id} onChange={e => setF({ ...f, staff_id: e.target.value })}><option value="">Select…</option>{staff.map(s => <option key={s.id} value={s.id}>{s.full_name}</option>)}</select></label>
      <label className="text-sm">Date<Input type="date" required value={f.date} onChange={e => setF({ ...f, date: e.target.value })} /></label>
      <label className="text-sm">Start time<Input type="time" required value={f.time} onChange={e => setF({ ...f, time: e.target.value })} /></label></div>
    <fieldset><legend className="text-sm">Services {dur > 0 && <span className="text-neutral-500">· {dur} min, ends {hm(tmin(f.time || "00:00") + dur)}</span>}</legend>
      <div className="flex flex-wrap gap-x-4 gap-y-1 mt-1">{svc.filter(s => s.is_active).map(s => <label key={s.id} className="text-sm flex gap-1 items-center"><input type="checkbox" checked={f.service_ids.includes(s.id)} onChange={() => tog(s.id)} />{s.name} ({s.duration_min}m)</label>)}</div></fieldset>
    <div className="flex gap-2"><Btn type="submit" disabled={!f.service_ids.length}>Book appointment</Btn><Btn type="button" variant="ghost" onClick={onClose}>Close</Btn></div><Msg m={m} /></form></Modal>;
}

export default function Appointments() {
  const { can } = useAuth(), write = can("appointments.write");
  const [day, setDay] = useState(todayEAT()), [rows, setRows] = useState([]), [staff, setStaff] = useState([]), [svc, setSvc] = useState([]), [filter, setFilter] = useState("all"), [stylist, setStylist] = useState(""),
    [selId, setSelId] = useState(null), [modal, setModal] = useState(null), [m, setM] = useState(), [rs, setRs] = useState({ date: "", time: "", staff: "" });
  const seq = useRef(0);   // only the newest request may update the screen, so a slow answer for another day can never overwrite it
  const load = useCallback(() => { const mine = ++seq.current;
    return api.get("/appointments", { params: { day: new Date(`${day}T00:00:00+03:00`).toISOString() } })
      .then(r => { if (mine === seq.current) setRows(r.data.map(a => ({ ...a, s: minOf(a.start_at), e: minOf(a.end_at) }))); }).catch(e => mine === seq.current && setM({ text: err(e) })); }, [day]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { api.get("/staff").then(r => setStaff(r.data.filter(s => s.is_active))).catch(() => {}); api.get("/services").then(r => setSvc(r.data)).catch(() => {}); }, []);
  const people = staff.length ? staff : [...new Map(rows.map(a => [a.staff_id, { id: a.staff_id, full_name: a.staff_name }])).values()];
  const cols = people.filter(s => !stylist || String(s.id) === stylist);
  const vis = rows.filter(a => (filter === "all" || a.status === filter) && (!stylist || String(a.staff_id) === stylist));
  const sel = rows.find(a => a.id === selId), price = n => svc.find(s => s.name === n)?.price || 0;
  const live = rows.filter(a => a.status === "booked" || a.status === "completed"), cnt = k => rows.filter(a => a.status === k).length;
  useEffect(() => { if (sel) setRs({ date: day, time: hm(sel.s), staff: String(sel.staff_id) }); }, [selId]); // eslint-disable-line
  const act = async fn => { try { const goTo = await fn(); setM({ ok: 1, text: "Updated" }); typeof goTo === "string" && goTo !== day ? setDay(goTo) : await load(); } catch (x) { setM({ text: err(x) }); } };
  const slot = (e, s) => { if (!write) return; const y = e.clientY - e.currentTarget.getBoundingClientRect().top, min = Math.round((H0 * 60 + y / HP * 60) / 30) * 30; setModal({ staff: String(s.id), min: Math.min(Math.max(min, H0 * 60), H1 * 60 - 30), date: day }); };
  const nowMin = day === todayEAT() ? minOf(new Date().toISOString()) : null;
  return <div className="space-y-4">
    <Hero img="/appointments-bg.jpg"><div><h1 className="text-2xl font-semibold">Appointments</h1><div className="opacity-85 text-sm">{longDate(day)}{day === todayEAT() && " (today)"}</div></div>
      <div className="flex flex-wrap items-center gap-2"><Btn variant="ghost" aria-label="Previous day" className="!text-white" onClick={() => { setDay(addDays(day, -1)); setSelId(null); }}>‹</Btn>
        <input type="date" aria-label="Day" value={day} onChange={e => e.target.value && (setDay(e.target.value), setSelId(null))} className="rounded-lg px-2 py-2 text-sm text-navy" />
        <Btn variant="ghost" aria-label="Next day" className="!text-white" onClick={() => { setDay(addDays(day, 1)); setSelId(null); }}>›</Btn><Btn variant="ghost" className="!text-white" onClick={() => { setDay(todayEAT()); setSelId(null); }}>Today</Btn>
        {write && <Btn onClick={() => setModal({ date: day })}>+ New appointment</Btn>}</div></Hero>
    <div className="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-6 gap-3">
      <Kpi label="Appointments" value={rows.length} /><Kpi label="Upcoming" value={cnt("booked")} /><Kpi label="Completed" value={cnt("completed")} /><Kpi label="Cancelled / no-show" value={cnt("cancelled") + cnt("no_show")} />
      <Kpi label="Booked hours" value={(live.reduce((t, a) => t + a.e - a.s, 0) / 60).toFixed(1) + " h"} /><Kpi label="Expected revenue" value={kes(live.reduce((t, a) => t + a.services.reduce((x, n) => x + price(n), 0), 0))} /></div>
    <div className="flex flex-wrap items-center gap-2">{[["all", "All"], ["booked", "Booked"], ["completed", "Completed"], ["cancelled", "Cancelled"], ["no_show", "No-show"]].map(([k, l]) => <Chip key={k} on={filter === k} onClick={() => setFilter(k)}>{l}</Chip>)}
      <select aria-label="Filter by stylist" className={inp + " !w-auto"} value={stylist} onChange={e => setStylist(e.target.value)}><option value="">All stylists</option>{people.map(s => <option key={s.id} value={s.id}>{s.full_name}</option>)}</select></div>
    <Msg m={m} />
    <Card className="overflow-x-auto"><div className="grid min-w-[640px]" style={{ gridTemplateColumns: `52px repeat(${Math.max(cols.length, 1)}, minmax(150px,1fr))` }}>
      <div /> {cols.map(s => <div key={s.id} className="p-2 font-semibold border-b border-neutral-200 dark:border-blue-950">{s.full_name}</div>)}{!cols.length && <div className="p-2 text-neutral-500">No stylists yet.</div>}
      <div>{Array.from({ length: H1 - H0 }, (_, i) => <div key={i} style={{ height: HP }} className="text-xs text-neutral-500 pt-0.5">{String(H0 + i).padStart(2, "0")}:00</div>)}</div>
      {cols.map(s => <div key={s.id} data-col={s.full_name} onClick={e => slot(e, s)} className={`relative border-l border-neutral-200 dark:border-blue-950 ${write ? "cursor-cell" : ""}`} style={{ height: (H1 - H0) * HP, backgroundImage: `repeating-linear-gradient(to bottom,transparent 0,transparent ${HP - 1}px,rgba(120,120,160,.25) ${HP - 1}px,rgba(120,120,160,.25) ${HP}px)` }}>
        {nowMin >= H0 * 60 && nowMin < H1 * 60 && <div className="absolute inset-x-0 h-0.5 bg-brand z-10 pointer-events-none" style={{ top: (nowMin - H0 * 60) / 60 * HP }} />}
        {vis.filter(a => a.staff_id === s.id).map(a => <button key={a.id} type="button" data-appt={a.id} onClick={e => { e.stopPropagation(); setSelId(a.id); }} style={{ top: (a.s - H0 * 60) / 60 * HP, height: Math.max(28, (a.e - a.s) / 60 * HP - 3) }}
          className={`absolute inset-x-1 text-left text-xs leading-tight p-1.5 rounded-lg border-l-4 overflow-hidden !bg-transparent text-inherit ${TONE[a.status]} ${selId === a.id ? "ring-2 ring-current" : ""}`}><b>{a.client_name}</b><br />{hm(a.s)} - {hm(a.e)} {a.services.join(", ")}</button>)}</div>)}</div>
      <div className="flex flex-wrap gap-4 text-xs text-neutral-500 mt-2">{Object.entries(LABEL).map(([k, l]) => <span key={k}>{l}</span>)}<span>{write ? "Click an empty slot to book" : "Read-only"}</span></div></Card>
    <Card>{!sel ? <p className="text-sm text-neutral-500">Select an appointment to see its details and actions{write && ", or click an empty slot to book"}.</p> : <div className="space-y-3">
      <div><h2 className="text-lg font-semibold">{sel.client_name}</h2><p className="text-sm text-neutral-500">{sel.services.join(", ")} · {hm(sel.s)} - {hm(sel.e)} ({sel.e - sel.s} min) · {sel.staff_name} · {kes(sel.services.reduce((x, n) => x + price(n), 0))}</p>
        <p className="text-sm">Status: <b>{LABEL[sel.status]}</b></p></div>
      {sel.status === "booked" && write && <><div className="flex flex-wrap gap-2"><Btn onClick={() => act(() => api.post(`/appointments/${sel.id}/status/completed`))}>Complete</Btn><Btn variant="ghost" onClick={() => act(() => api.post(`/appointments/${sel.id}/status/no_show`))}>No-show</Btn><Btn variant="ghost" onClick={() => act(() => api.post(`/appointments/${sel.id}/status/cancelled`))}>Cancel</Btn></div>
        <div className="flex flex-wrap items-end gap-2"><label className="text-sm">Date<Input type="date" value={rs.date} onChange={e => setRs({ ...rs, date: e.target.value })} /></label><label className="text-sm">Time<Input type="time" value={rs.time} onChange={e => setRs({ ...rs, time: e.target.value })} /></label>
          <label className="text-sm">Stylist<select className={inp} value={rs.staff} onChange={e => setRs({ ...rs, staff: e.target.value })}>{people.map(s => <option key={s.id} value={s.id}>{s.full_name}</option>)}</select></label>
          <Btn variant="ghost" onClick={() => act(async () => { await api.post(`/appointments/${sel.id}/reschedule`, { start_at: isoAt(rs.date, rs.time), staff_id: +rs.staff }); return rs.date; })}>Reschedule</Btn></div></>}
      </div>}</Card>
    {modal && <Booking staff={staff} svc={svc} init={modal} onClose={() => setModal(null)} onDone={d => { setModal(null); setSelId(null); d === day ? load() : setDay(d); setM({ ok: 1, text: "Appointment booked" }); }} />}</div>;
}
