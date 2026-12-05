import { useEffect, useState } from "react";
import { api, err, dt } from "../api";
import { useAuth } from "../auth";
import { Card, Btn, Input, Msg, Table, Title, inp } from "../ui";
const today = () => new Date().toLocaleDateString("en-CA", { timeZone: "Africa/Nairobi" });
export default function Appointments() {
  const { can } = useAuth(), [day, setDay] = useState(today()), [rows, setRows] = useState([]), [staff, setStaff] = useState([]), [svc, setSvc] = useState([]),
    [q, setQ] = useState(""), [cl, setCl] = useState([]), [f, setF] = useState({ client_id: "", staff_id: "", service_ids: [], start: "" }), [m, setM] = useState(), [rs, setRs] = useState(null);
  const load = () => api.get("/appointments", { params: { day: new Date(`${day}T00:00:00+03:00`).toISOString() } }).then(r => setRows(r.data));
  useEffect(() => { load(); }, [day]);
  useEffect(() => { api.get("/staff").then(r => setStaff(r.data.filter(s => s.is_active))); api.get("/services").then(r => setSvc(r.data.filter(s => s.is_active))); }, []);
  useEffect(() => { api.get("/clients", { params: { q } }).then(r => setCl(r.data)); }, [q]);
  const mins = svc.filter(s => f.service_ids.includes(s.id)).reduce((a, s) => a + s.duration_min, 0);
  const create = async e => { e.preventDefault(); try { await api.post("/appointments", { client_id: +f.client_id, staff_id: +f.staff_id, service_ids: f.service_ids, start_at: new Date(f.start).toISOString() }); setM({ ok: 1, text: "Booked" }); load(); } catch (x) { setM({ text: err(x) }); } };
  const act = async (fn) => { try { await fn(); setRs(null); setM({ ok: 1, text: "Updated" }); load(); } catch (x) { setM({ text: err(x) }); } };
  const tog = id => setF({ ...f, service_ids: f.service_ids.includes(id) ? f.service_ids.filter(x => x !== id) : [...f.service_ids, id] });
  return <div className="space-y-4 rounded-2xl p-4 md:p-6 bg-cover" style={{ backgroundImage: "linear-gradient(rgba(11,20,87,.28),rgba(11,20,87,.28)), url(/appointments-bg.jpg)", backgroundPosition: "center 18%" }}><div className="inline-block bg-white dark:bg-navy rounded-xl px-4 pt-3"><Title>Appointments</Title></div>
    {can("appointments.write") && <Card><form onSubmit={create} className="grid sm:grid-cols-2 gap-3">
      <label className="text-sm">Find client<Input placeholder="Name or phone" value={q} onChange={e => setQ(e.target.value)} /></label>
      <label className="text-sm">Client<select required className={inp} value={f.client_id} onChange={e => setF({ ...f, client_id: e.target.value })}><option value="">Select…</option>{cl.map(c => <option key={c.id} value={c.id}>{c.full_name} · {c.phone}</option>)}</select></label>
      <label className="text-sm">Stylist<select required className={inp} value={f.staff_id} onChange={e => setF({ ...f, staff_id: e.target.value })}><option value="">Select…</option>{staff.map(s => <option key={s.id} value={s.id}>{s.full_name}</option>)}</select></label>
      <label className="text-sm">Start<Input type="datetime-local" required value={f.start} onChange={e => setF({ ...f, start: e.target.value })} /></label>
      <fieldset className="sm:col-span-2"><legend className="text-sm">Services {mins > 0 && <span className="text-neutral-500">· total duration {mins} min</span>}</legend>
        <div className="flex flex-wrap gap-3 mt-1">{svc.map(s => <label key={s.id} className="text-sm flex gap-1 items-center"><input type="checkbox" checked={f.service_ids.includes(s.id)} onChange={() => tog(s.id)} />{s.name} ({s.duration_min}m)</label>)}</div></fieldset>
      <Btn type="submit" disabled={!f.service_ids.length}>Book appointment</Btn></form></Card>}
    <Card><div className="mb-3 max-w-xs"><Input type="date" aria-label="Day" value={day} onChange={e => setDay(e.target.value)} /></div><Msg m={m} />
      <Table rows={rows} cols={[{ label: "Time", render: r => `${dt(r.start_at)} → ${new Date(r.end_at).toLocaleTimeString("en-KE", { timeZone: "Africa/Nairobi", timeStyle: "short" })}` }, { label: "Client", k: "client_name" }, { label: "Stylist", k: "staff_name" },
        { label: "Services", render: r => r.services.join(", ") }, { label: "Status", k: "status" },
        { label: "", render: r => r.status === "booked" && can("appointments.write") && (rs?.id === r.id
          ? <span className="flex gap-1"><input type="datetime-local" className={inp} onChange={e => setRs({ id: r.id, v: e.target.value })} /><Btn onClick={() => act(() => api.post(`/appointments/${r.id}/reschedule`, { start_at: new Date(rs.v).toISOString() }))}>Save</Btn></span>
          : <span className="flex gap-1"><Btn variant="ghost" onClick={() => setRs({ id: r.id })}>Reschedule</Btn><Btn variant="ghost" onClick={() => act(() => api.post(`/appointments/${r.id}/status/completed`))}>Complete</Btn><Btn variant="ghost" onClick={() => act(() => api.post(`/appointments/${r.id}/status/cancelled`))}>Cancel</Btn><Btn variant="ghost" onClick={() => act(() => api.post(`/appointments/${r.id}/status/no_show`))}>No-show</Btn></span>) }]} /></Card></div>;
}
