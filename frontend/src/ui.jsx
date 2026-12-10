export const Card = ({ children, className = "" }) => <div className={`min-w-0 bg-white dark:bg-navy border border-neutral-200 dark:border-blue-950 rounded-xl p-4 ${className}`}>{children}</div>;
export const Btn = ({ variant, className = "", ...p }) => <button {...p} className={`px-3 py-2 rounded-lg text-sm font-medium disabled:opacity-50 ${variant === "ghost" ? "border border-neutral-300 dark:border-neutral-700" : "bg-brand text-navy"} ${className}`} />;
export const Msg = ({ m }) => m ? <p role="status" className={`text-sm ${m.ok ? "text-green-600" : "text-red-600"}`}>{m.text}</p> : null;
export const inp = "w-full rounded-lg border border-neutral-300 dark:border-neutral-700 bg-transparent px-3 py-2 text-sm";
export const Input = p => <input {...p} className={inp + " " + (p.className || "")} />;
export function Field({ f, value, onChange }) {
  const id = "f-" + f.k;
  return <label htmlFor={id} className="block text-sm"><span className="text-neutral-500">{f.label}</span>
    {f.type === "select" ? <select id={id} className={inp} value={value ?? ""} onChange={e => onChange(e.target.value)} required={f.req}><option value="">Select…</option>{f.opts.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
    : f.type === "checkbox" ? <input id={id} type="checkbox" className="block mt-2 h-4 w-4" checked={value ?? true} onChange={e => onChange(e.target.checked)} />
    : <input id={id} className={inp} type={f.type || "text"} step={f.type === "number" ? "any" : undefined} value={value ?? ""} onChange={e => onChange(e.target.value)} required={f.req} />}</label>;
}
export function Table({ cols, rows, onRow }) {
  return <div className="overflow-x-auto"><table className="w-full text-sm"><thead><tr>{cols.map(c => <th key={c.label} className="text-left font-medium text-neutral-500 py-2 pr-3 whitespace-nowrap">{c.label}</th>)}</tr></thead>
    <tbody>{rows.map((r, i) => <tr key={r.id ?? i} onClick={() => onRow?.(r)} className={`border-t border-neutral-200 dark:border-blue-950 ${onRow ? "cursor-pointer hover:bg-black/5 dark:hover:bg-white/5" : ""}`}>
      {cols.map(c => <td key={c.label} className="py-2 pr-3 whitespace-nowrap">{c.render ? c.render(r) : String(r[c.k] ?? "")}</td>)}</tr>)}</tbody></table>
    {!rows.length && <p className="text-sm text-neutral-500 py-3">Nothing here yet.</p>}</div>;
}
export const Title = ({ children }) => <h1 className="text-2xl font-semibold mb-4">{children}</h1>;
