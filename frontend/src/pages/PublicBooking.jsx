import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, CalendarDays, Check, Clock3, Scissors, Sparkles } from "lucide-react";
import { api, err, kes, dt } from "../api";

const nairobiDate = (date = new Date()) => new Intl.DateTimeFormat("en-CA", {
  timeZone: "Africa/Nairobi", year: "numeric", month: "2-digit", day: "2-digit",
}).format(date);
const times = Array.from({ length: 18 }, (_, i) => {
  const total = 8 * 60 + i * 30;
  return `${String(Math.floor(total / 60)).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;
});
const inputClass = "mt-1 w-full rounded-xl border border-stone-200 bg-white px-3.5 py-3 text-sm text-stone-900 outline-none transition focus:border-rose-400 focus:ring-4 focus:ring-rose-100";

export default function PublicBooking() {
  const [catalog, setCatalog] = useState({ services: [], staff: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [success, setSuccess] = useState(null);
  const [form, setForm] = useState({ full_name: "", phone: "", email: "", staff_id: "", service_ids: [], date: nairobiDate(new Date(Date.now() + 86400000)), time: "" });
  const [slots, setSlots] = useState(null);   // null = not asked yet, [] = nothing free

  useEffect(() => {
    api.get("/public/catalog").then(r => setCatalog(r.data)).catch(e => setError(err(e))).finally(() => setLoading(false));
  }, []);

  useEffect(() => {   // only offer times that can really be booked for this stylist, day and set of services
    if (!form.staff_id || !form.date || !form.service_ids.length) { setSlots(null); return; }
    let off = false; setSlots(null);
    api.get("/public/slots", { params: { staff_id: form.staff_id, date: form.date, service_ids: form.service_ids.join(",") } })
      .then(r => { if (off) return; setSlots(r.data.slots); setForm(f => ({ ...f, time: r.data.slots.includes(f.time) ? f.time : (r.data.slots[0] || "") })); })
      .catch(() => !off && setSlots([]));
    return () => { off = true; };
  }, [form.staff_id, form.date, form.service_ids.join(",")]); // eslint-disable-line
  useEffect(() => { if (error) document.getElementById("booking-error")?.scrollIntoView({ behavior: "smooth", block: "center" }); }, [error]);

  const selected = useMemo(() => catalog.services.filter(s => form.service_ids.includes(s.id)), [catalog.services, form.service_ids]);
  const duration = selected.reduce((sum, s) => sum + s.duration_min, 0);
  const total = selected.reduce((sum, s) => sum + Number(s.price), 0);
  const update = (key, value) => setForm(old => ({ ...old, [key]: value }));
  const toggleService = id => update("service_ids", form.service_ids.includes(id) ? form.service_ids.filter(x => x !== id) : [...form.service_ids, id]);

  async function submit(event) {
    event.preventDefault(); setError(""); setSaving(true);
    try {
      const start = new Date(`${form.date}T${form.time}:00+03:00`);
      const response = await api.post("/public/bookings", {
        full_name: form.full_name.trim(), phone: form.phone.trim(), email: form.email.trim() || null,
        staff_id: Number(form.staff_id), service_ids: form.service_ids, start_at: start.toISOString(),
      });
      setSuccess(response.data);
    } catch (e) { setError(err(e)); } finally { setSaving(false); }
  }

  if (success) return <div className="min-h-screen bg-[#faf7f5] px-4 py-10 text-stone-800">
    <div className="mx-auto max-w-xl rounded-3xl bg-white p-8 text-center shadow-xl shadow-rose-900/5 sm:p-12">
      <div className="mx-auto mb-5 grid h-16 w-16 place-items-center rounded-full bg-emerald-50 text-emerald-600"><Check size={30} /></div>
      <p className="text-xs font-semibold uppercase tracking-[.25em] text-rose-500">Talehu Beauty Parlour</p>
      <h1 className="mt-3 text-3xl font-semibold">You're on our calendar!</h1>
      <p className="mt-3 text-stone-500">Your appointment request is confirmed. We look forward to seeing you.</p>
      <div className="my-7 rounded-2xl bg-[#faf7f5] p-5 text-left text-sm leading-7">
        <p><strong>When:</strong> {dt(success.start_at)}</p><p><strong>With:</strong> {success.staff_name}</p>
        <p><strong>Services:</strong> {success.services.join(", ")}</p><p><strong>Booking reference:</strong> #{success.id}</p>
      </div>
      <button onClick={() => { setSuccess(null); update("service_ids", []); }} className="rounded-xl bg-stone-900 px-5 py-3 text-sm font-medium text-white hover:bg-stone-700">Book another visit</button>
      <p className="mt-5"><Link to="/login" className="text-sm text-stone-500 underline">Staff sign in</Link></p>
    </div>
  </div>;

  return <div className="min-h-screen bg-[#faf7f5] text-stone-800">
    <header className="border-b border-stone-200/70 bg-white/80">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-5 py-4 sm:px-8">
        <Link to="/book" className="text-sm font-semibold tracking-wide">TALEHU <span className="font-normal text-stone-500">BEAUTY PARLOUR</span></Link>
        <Link to="/login" className="text-sm text-stone-500 hover:text-stone-900">Staff sign in <ArrowLeft className="ml-1 inline rotate-180" size={14} /></Link>
      </div>
    </header>
    <main className="mx-auto grid max-w-6xl gap-10 px-5 py-9 sm:px-8 lg:grid-cols-[.8fr_1.2fr] lg:gap-16 lg:py-14">
      <section className="lg:sticky lg:top-10 lg:self-start">
        <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[.24em] text-rose-500"><Sparkles size={15} /> A little time for you</p>
        <h1 className="mt-4 max-w-lg text-4xl font-semibold leading-tight tracking-tight sm:text-5xl">Your next feel-good moment starts here.</h1>
        <p className="mt-5 max-w-md leading-7 text-stone-500">Choose your services, pick your stylist and reserve a time. We can't wait to welcome you.</p>
        <div className="mt-8 grid grid-cols-2 gap-3">
          <div className="rounded-2xl bg-white p-4"><Scissors className="mb-3 text-rose-500" size={19} /><p className="text-sm font-medium">Thoughtful care</p><p className="mt-1 text-xs leading-5 text-stone-500">Services tailored to you</p></div>
          <div className="rounded-2xl bg-white p-4"><Clock3 className="mb-3 text-rose-500" size={19} /><p className="text-sm font-medium">Easy booking</p><p className="mt-1 text-xs leading-5 text-stone-500">Pick a time that works</p></div>
        </div>
        <p className="mt-6 text-xs text-stone-400">Appointment times are shown in East Africa Time (EAT).</p>
      </section>

      <form onSubmit={submit} className="rounded-3xl bg-white p-5 shadow-xl shadow-rose-900/5 sm:p-8">
        <div className="mb-7 flex items-center justify-between">
          <div><p className="text-xs font-semibold uppercase tracking-[.2em] text-rose-500">Online booking</p><h2 className="mt-1 text-2xl font-semibold">Make it yours</h2></div>
          <CalendarDays className="text-rose-400" size={25} />
        </div>
        {error && <p id="booking-error" role="alert" className="mb-5 rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>}
        {loading ? <p className="py-10 text-center text-sm text-stone-500">Loading available services…</p> : <>
          <fieldset>
            <legend className="mb-3 text-sm font-semibold">1. Choose your services</legend>
            <div className="grid gap-2 sm:grid-cols-2">
              {catalog.services.map(service => {
                const active = form.service_ids.includes(service.id);
                return <button type="button" key={service.id} onClick={() => toggleService(service.id)} aria-pressed={active} className={`rounded-2xl border p-4 text-left transition ${active ? "border-rose-400 bg-rose-50/70 ring-2 ring-rose-100" : "border-stone-200 hover:border-rose-200"}`}>
                  <span className="flex items-start justify-between gap-2"><span className="font-medium">{service.name}</span><span className={`grid h-5 w-5 shrink-0 place-items-center rounded-full border ${active ? "border-rose-500 bg-rose-500 text-white" : "border-stone-300"}`}>{active && <Check size={13} />}</span></span>
                  <span className="mt-2 block text-xs text-stone-500">{service.duration_min} min <span className="mx-1">·</span> {kes(service.price)}</span>
                </button>;
              })}
            </div>
            {!catalog.services.length && <p className="text-sm text-stone-500">No services are available to book right now. Please contact the salon.</p>}
          </fieldset>

          <div className="mt-7 grid gap-4 sm:grid-cols-2">
            <label className="text-sm font-medium">2. Stylist<select required className={inputClass} value={form.staff_id} onChange={e => update("staff_id", e.target.value)}><option value="">Choose a stylist</option>{catalog.staff.map(s => <option value={s.id} key={s.id}>{s.full_name}</option>)}</select></label>
            <label className="text-sm font-medium">3. Date<input required type="date" min={nairobiDate()} className={inputClass} value={form.date} onChange={e => update("date", e.target.value)} /></label>
            <label className="text-sm font-medium sm:col-span-2">4. Start time (EAT)<select required className={inputClass} value={form.time} onChange={e => update("time", e.target.value)}>{slots === null && <option value="">{form.staff_id && form.service_ids.length ? "Checking availability…" : "Choose services and a stylist first"}</option>}
              {slots && !slots.length && <option value="">No free times - try another day or stylist</option>}
              {(slots || []).map(t => <option value={t} key={t}>{new Date(`2000-01-01T${t}:00`).toLocaleTimeString("en-KE", { hour: "numeric", minute: "2-digit" })}</option>)}</select></label>
          </div>

          <div className="mt-7 grid gap-4 sm:grid-cols-2">
            <label className="text-sm font-medium">Your name<input required minLength={2} maxLength={120} autoComplete="name" className={inputClass} placeholder="Full name" value={form.full_name} onChange={e => update("full_name", e.target.value)} /></label>
            <label className="text-sm font-medium">Phone number<input required type="tel" autoComplete="tel" pattern="[+0-9 ()\-]{9,20}" title="Enter your phone number, for example 0712 345 678" className={inputClass} placeholder="0712 345 678" value={form.phone} onChange={e => update("phone", e.target.value.replace(/[\s()-]/g, ""))} /></label>
            <label className="text-sm font-medium sm:col-span-2">Email <span className="font-normal text-stone-400">(optional)</span><input type="email" autoComplete="email" className={inputClass} placeholder="you@example.com" value={form.email} onChange={e => update("email", e.target.value)} /></label>
          </div>
          {!!selected.length && <div className="mt-6 flex items-center justify-between rounded-2xl bg-[#faf7f5] px-4 py-3 text-sm"><span className="text-stone-500">{selected.length} service{selected.length === 1 ? "" : "s"} · {duration} min</span><strong>{kes(total)}</strong></div>}
          <button type="submit" disabled={saving || loading || !selected.length || !catalog.staff.length || !form.time} className="mt-5 w-full rounded-xl bg-stone-900 px-5 py-3.5 text-sm font-semibold text-white transition hover:bg-rose-700 disabled:cursor-not-allowed disabled:opacity-50">{saving ? "Confirming your appointment…" : "Confirm appointment"}</button>
          <p className="mt-3 text-center text-xs text-stone-400">Your details are used only to manage your salon booking.</p>
        </>}
      </form>
    </main>
    <footer className="border-t border-stone-200/70 px-5 py-5 text-center text-xs text-stone-400">Talehu Beauty Parlour <span className="mx-1">·</span> A moment for yourself</footer>
  </div>;
}
