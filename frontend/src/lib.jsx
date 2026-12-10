import { useEffect } from "react";
import { Card, Btn } from "./ui";
export const TZ = "Africa/Nairobi";
export const dayOf = d => new Date(d).toLocaleDateString("en-CA", { timeZone: TZ });
export const todayEAT = () => dayOf(new Date());
export const addDays = (s, n) => { const d = new Date(s + "T12:00:00+03:00"); d.setUTCDate(d.getUTCDate() + n); return dayOf(d); };
export const weekday = s => new Date(s + "T12:00:00+03:00").getUTCDay(); // 0 = Sunday
export const minOf = iso => { const [h, m] = new Date(iso).toLocaleTimeString("en-GB", { timeZone: TZ, hour: "2-digit", minute: "2-digit", hour12: false }).split(":"); return +h * 60 + +m; };
export const hm = m => String(Math.floor(m / 60)).padStart(2, "0") + ":" + String(m % 60).padStart(2, "0");
export const tmin = t => { const [h, m] = t.split(":"); return +h * 60 + +m; };
export const isoAt = (day, time) => `${day}T${time}:00+03:00`;
export const longDate = s => new Date(s + "T12:00:00+03:00").toLocaleDateString("en-KE", { timeZone: TZ, weekday: "long", day: "numeric", month: "long", year: "numeric" });
export const shortDate = s => new Date(s + "T12:00:00+03:00").toLocaleDateString("en-KE", { timeZone: TZ, day: "numeric", month: "short", year: "numeric" });
export const monthLabel = m => new Date(m + "-01T12:00:00+03:00").toLocaleDateString("en-KE", { timeZone: TZ, month: "long", year: "numeric" });
export const shiftMonth = (m, n) => { const [y, mo] = m.split("-").map(Number); return new Date(Date.UTC(y, mo - 1 + n, 1)).toISOString().slice(0, 7); };
export const pct = (a, b) => b ? Math.round(a / b * 1000) / 10 : 0;
export const DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
export function downloadCsv(name, rows) {
  const csv = rows.map(r => r.map(c => `"${String(c ?? "").replace(/"/g, '""')}"`).join(",")).join("\n");
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" })); a.download = name; a.click(); URL.revokeObjectURL(a.href);
}
export function Modal({ title, onClose, children }) {
  useEffect(() => { const k = e => e.key === "Escape" && onClose(); addEventListener("keydown", k); return () => removeEventListener("keydown", k); }, [onClose]);
  return <div className="fixed inset-0 z-[60] grid place-items-center p-4 bg-black/50 no-print" onMouseDown={e => e.target === e.currentTarget && onClose()}>
    <Card className="w-full max-w-xl max-h-[90vh] overflow-auto" ><div role="dialog" aria-label={title}><h2 className="text-lg font-semibold mb-3">{title}</h2>{children}</div></Card></div>;
}
export const Seg = ({ value, options, onChange }) => <div className="inline-flex rounded-lg border border-neutral-300 dark:border-blue-900 overflow-hidden" role="group">
  {options.map(([v, l]) => <button key={v} type="button" aria-pressed={value === v} onClick={() => onChange(v)} className={`px-3 py-2 text-sm ${value === v ? "bg-brand text-navy font-medium" : ""}`}>{l}</button>)}</div>;
export const Chip = ({ on, ...p }) => <button type="button" aria-pressed={on} {...p} className={`px-3 py-1.5 rounded-full text-sm border ${on ? "bg-brand text-navy border-brand" : "border-neutral-300 dark:border-blue-900"}`} />;
export const Kpi = ({ label, value, sub, subTone, bad }) => <Card><div className="text-sm text-neutral-500">{label}</div><div className={`text-xl md:text-2xl font-semibold whitespace-nowrap ${bad ? "text-red-600" : ""}`}>{value}</div>{sub && <div className={`text-sm ${subTone === "up" ? "text-emerald-600" : subTone === "dn" ? "text-amber-600" : "text-neutral-500"}`}>{sub}</div>}</Card>;
export const delta = (cur, prev, inverse) => { if (!prev) return { sub: "no earlier data" }; const x = (cur - prev) / prev * 100, up = x >= 0; return { sub: `${up ? "▲" : "▼"} ${Math.abs(x).toFixed(0)}% vs previous`, subTone: (inverse ? !up : up) ? "up" : "dn" }; };
export const HBar = ({ label, value, max, tone = "bg-brand", right }) => <div className="grid grid-cols-[104px_1fr_auto] gap-2 items-center my-2 text-sm"><span className="truncate">{label}</span>
  <div className="h-2.5 rounded bg-neutral-300/40 dark:bg-white/10 overflow-hidden"><div className={`h-full ${tone}`} style={{ width: `${Math.min(100, max ? value / max * 100 : 0)}%` }} /></div><b className="font-medium whitespace-nowrap">{right}</b></div>;
export const Hero = ({ img, children }) => <div className="rounded-2xl p-4 md:p-5 mb-4 flex flex-wrap items-center justify-between gap-3 text-white" style={{ backgroundImage: `linear-gradient(90deg,rgba(11,20,87,.9),rgba(11,20,87,.4)),url(${img})`, backgroundSize: "cover", backgroundPosition: "center 28%" }}>{children}</div>;
