import { useCallback, useEffect, useState } from "react";
import { api, err, kes, dt } from "../api";
import { useAuth } from "../auth";
import { Card, Btn, Input, Msg, Table, inp } from "../ui";
import { Kpi, DAYS } from "../lib";
const ORDER = [1, 2, 3, 4, 5, 6, 0];
const blank = { full_name: "", title: "Stylist", phone: "", email: "", commission_rate: 10, user_id: "", is_active: true, work_days: [1, 2, 3, 4, 5, 6], shift_start: "08:00", shift_end: "18:00", skills: [], all: true };
const sched = s => (s.work_days?.length === 7 ? "Every day" : ORDER.filter(d => (s.work_days || [1, 2, 3, 4, 5, 6]).includes(d)).map(d => DAYS[d]).join(", ")) + ` ${s.shift_start || "08:00"} - ${s.shift_end || "18:00"}`;
const hrs = (a, now) => Math.max(0, ((a.clock_out ? new Date(a.clock_out) : now) - new Date(a.clock_in)) / 36e5);

export default function Staff() {
  const { can } = useAuth(), edit = can("staff.write"), clock = can("attendance.write");
  const [staff, setStaff] = useState([]), [svc, setSvc] = useState([]), [users, setUsers] = useState([]), [today, setToday] = useState([]), [perf, setPerf] = useState([]), [comm, setComm] = useState([]);
  const [sel, setSel] = useState(null), [form, setForm] = useState(blank), [hist, setHist] = useState([]), [m, setM] = useState();
  const load = useCallback(async () => {
    const g = (u, p) => api.get(u, { params: p }).then(r => r.data).catch(() => []);
    const [s, sv, u, t, pf, cm] = await Promise.all([g("/staff"), g("/services"), g("/users"), g("/staff/reports/attendance-today"), g("/staff/reports/performance", { period: "daily" }), g("/staff/reports/commissions", { period: "daily" })]);
    setStaff(s); setSvc(sv); setUsers(u); setToday(t); setPerf(pf); setComm(cm);
  }, []);
  useEffect(() => { load(); }, [load]);
  const open = s => { setSel(s.id); setM(undefined); setForm({ ...s, phone: s.phone || "", email: s.email || "", user_id: s.user_id || "", title: s.title || "Stylist", work_days: s.work_days || [1, 2, 3, 4, 5, 6], shift_start: s.shift_start || "08:00", shift_end: s.shift_end || "18:00", skills: s.skills || [], all: !(s.skills || []).length });
    api.get(`/staff/${s.id}/attendance`).then(r => setHist(r.data)).catch(() => setHist([])); };
  const now = new Date(), openSess = id => today.find(a => a.staff_id === id && !a.clock_out), hoursOf = id => today.filter(a => a.staff_id === id).reduce((t, a) => t + hrs(a, now), 0);
  const body = () => ({ full_name: form.full_name.trim(), title: form.title.trim() || "Stylist", phone: form.phone.replace(/\s/g, "") || null, email: form.email.trim() || null, commission_rate: Number(form.commission_rate), user_id: form.user_id ? Number(form.user_id) : null,
    is_active: form.is_active, work_days: form.work_days, shift_start: form.shift_start, shift_end: form.shift_end, skills: form.all ? [] : form.skills });
  const save = async e => { e.preventDefault(); if (!form.work_days.length) return setM({ text: "Choose at least one working day." }); if (!form.all && !form.skills.length) return setM({ text: "Choose at least one service this person offers." });
    try { const r = sel === "new" ? await api.post("/staff", body()) : await api.put(`/staff/${sel}`, body()); setM({ ok: 1, text: "Saved" }); await load(); open(r.data); } catch (x) { setM({ text: err(x) }); } };
  const clk = async s => { try { await api.post(`/staff/${s.id}/${openSess(s.id) ? "clock-out" : "clock-in"}`); await load(); if (sel === s.id) open(s); } catch (x) { setM({ text: err(x) }); } };
  const perfOf = id => perf.find(p => p.staff_id === id), commOf = id => Number(comm.find(c => c.staff_id === id)?.commission || 0);
  const tog = (k, v) => setForm({ ...form, [k]: form[k].includes(v) ? form[k].filter(x => x !== v) : [...form[k], v] });
  const cur = staff.find(s => s.id === sel), ro = !edit;
  return <div className="space-y-4">
    <div className="flex flex-wrap items-center justify-between gap-3"><div><h1 className="text-2xl font-semibold">Staff</h1><p className="text-sm text-neutral-500">Profiles, schedules, attendance and commission</p></div>
      {edit && <Btn onClick={() => { setSel("new"); setForm(blank); setHist([]); setM(undefined); }}>+ Add staff</Btn>}</div>
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-3"><Kpi label="Active staff" value={staff.filter(s => s.is_active).length} /><Kpi label="Clocked in now" value={staff.filter(s => openSess(s.id)).length} />
      <Kpi label="Hours worked today" value={staff.reduce((t, s) => t + hoursOf(s.id), 0).toFixed(1) + " h"} /><Kpi label="Commission earned today" value={kes(staff.reduce((t, s) => t + commOf(s.id), 0))} /></div>
    <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-3">{staff.map(s => { const on = openSess(s.id); return <Card key={s.id} className={`cursor-pointer ${sel === s.id ? "ring-2 ring-brand" : ""}`}>
      <div role="button" tabIndex={0} aria-label={`Open ${s.full_name}`} data-staff={s.full_name} onClick={() => open(s)} onKeyDown={e => (e.key === "Enter" || e.key === " ") && (e.preventDefault(), open(s))}>
        <div className="flex items-center gap-3"><div className="h-11 w-11 rounded-full bg-navy text-white grid place-items-center font-bold">{s.full_name[0].toUpperCase()}</div><div className="flex-1 min-w-0"><div className="font-semibold truncate">{s.full_name}</div><div className="text-sm text-neutral-500">{s.title || "Stylist"}</div></div>
          <span className={`text-xs rounded-full border px-2 py-0.5 ${!s.is_active ? "text-neutral-500" : on ? "text-emerald-600 border-emerald-600" : "text-neutral-500"}`}>{!s.is_active ? "Inactive" : on ? "In " + new Date(on.clock_in).toLocaleTimeString("en-GB", { timeZone: "Africa/Nairobi", hour: "2-digit", minute: "2-digit" }) : "Off"}</span></div>
        <p className="text-xs text-neutral-500 mt-2">{sched(s)}</p><p className="text-sm">Commission {Number(s.commission_rate)}% · earned today {kes(commOf(s.id))}</p></div>
      {s.is_active && clock && <Btn variant="ghost" className="mt-2" onClick={() => clk(s)}>{on ? "Clock out" : "Clock in"}</Btn>}</Card>; })}</div>
    {sel && <Card><form onSubmit={save} className="space-y-3"><div className="flex justify-between gap-2"><h2 className="text-lg font-semibold">{sel === "new" ? "New staff member" : form.full_name}</h2><Btn type="button" variant="ghost" onClick={() => setSel(null)}>Close</Btn></div>
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <label className="text-sm">Full name<Input required disabled={ro} value={form.full_name} onChange={e => setForm({ ...form, full_name: e.target.value })} /></label>
        <label className="text-sm">Job title<Input disabled={ro} value={form.title} onChange={e => setForm({ ...form, title: e.target.value })} /></label>
        <label className="text-sm">Phone<Input disabled={ro} placeholder="0712345678" value={form.phone} onChange={e => setForm({ ...form, phone: e.target.value })} /></label>
        <label className="text-sm">Email<Input type="email" disabled={ro} value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} /></label>
        <label className="text-sm">Commission %<Input type="number" min="0" max="100" step="0.5" disabled={ro} value={form.commission_rate} onChange={e => setForm({ ...form, commission_rate: e.target.value })} /></label>
        {users.length > 0 && <label className="text-sm">Login account (assigns role)<select className={inp} disabled={ro} value={form.user_id} onChange={e => setForm({ ...form, user_id: e.target.value })}><option value="">None</option>{users.map(u => <option key={u.id} value={u.id}>{u.full_name} ({u.role})</option>)}</select></label>}
        <label className="text-sm flex items-center gap-2 mt-6"><input type="checkbox" disabled={ro} checked={form.is_active} onChange={e => setForm({ ...form, is_active: e.target.checked })} />Active</label></div>
      <fieldset><legend className="text-sm text-neutral-500">Working days</legend><div className="flex flex-wrap gap-3">{ORDER.map(d => <label key={d} className="text-sm flex gap-1 items-center"><input type="checkbox" disabled={ro} checked={form.work_days.includes(d)} onChange={() => tog("work_days", d)} />{DAYS[d]}</label>)}</div></fieldset>
      <div className="grid grid-cols-2 gap-3 max-w-sm"><label className="text-sm">Shift starts<Input type="time" disabled={ro} value={form.shift_start} onChange={e => setForm({ ...form, shift_start: e.target.value })} /></label><label className="text-sm">Shift ends<Input type="time" disabled={ro} value={form.shift_end} onChange={e => setForm({ ...form, shift_end: e.target.value })} /></label></div>
      <fieldset><legend className="text-sm text-neutral-500">Services offered</legend><label className="text-sm flex gap-1 items-center mb-1"><input type="checkbox" disabled={ro} checked={form.all} onChange={e => setForm({ ...form, all: e.target.checked })} />Every service (including new ones)</label>
        {!form.all && <div className="flex flex-wrap gap-3">{svc.map(s => <label key={s.id} className="text-sm flex gap-1 items-center"><input type="checkbox" disabled={ro} checked={form.skills.includes(s.id)} onChange={() => tog("skills", s.id)} />{s.name}</label>)}</div>}</fieldset>
      {edit ? <Btn type="submit">{sel === "new" ? "Add staff member" : "Save changes"}</Btn> : <p className="text-sm text-neutral-500">Only managers and admins can edit profiles.</p>}<Msg m={m} />
      {cur && <><div className="grid grid-cols-2 lg:grid-cols-4 gap-3"><Kpi label="Services done today" value={perfOf(cur.id)?.services_done || 0} /><Kpi label="Revenue today" value={kes(perfOf(cur.id)?.revenue)} /><Kpi label="Commission today" value={kes(commOf(cur.id))} /><Kpi label="Hours today" value={hoursOf(cur.id).toFixed(1) + " h"} /></div>
        <h3 className="font-semibold">Attendance</h3><Table rows={hist.slice(0, 8)} cols={[{ label: "In", render: r => dt(r.clock_in) }, { label: "Out", render: r => r.clock_out ? dt(r.clock_out) : "Still in" }, { label: "Hours", render: r => r.hours ?? "" }]} /></>}</form></Card>}</div>;
}
