import { useEffect, useState } from "react";
import { api, err } from "./api";
import { Card, Btn, Field, Table, Msg, Title, Input } from "./ui";
export default function Resource({ title, endpoint, cols, fields, edit = "put", rowActions, searchable, params, bg }) {
  const [rows, setRows] = useState([]), [form, setForm] = useState({}), [id, setId] = useState(null), [m, setM] = useState(), [q, setQ] = useState("");
  const load = () => api.get(endpoint, { params: { ...params, ...(q ? { q } : {}) } }).then(r => setRows(r.data)).catch(e => setM({ text: err(e) }));
  useEffect(() => { load(); }, [endpoint, q]);
  const body = () => Object.fromEntries(fields.filter(f => form[f.k] !== undefined && form[f.k] !== "" && form[f.k] !== null)
    .map(f => [f.k, f.type === "number" || f.num ? Number(form[f.k]) : form[f.k]]));
  const save = async e => { e.preventDefault(); try { id ? await api[edit](`${endpoint}/${id}`, body()) : await api.post(endpoint, body()); setForm({}); setId(null); setM({ ok: 1, text: "Saved" }); load(); } catch (x) { setM({ text: err(x) }); } };
  const all = rowActions ? [...cols, { label: "", render: r => rowActions(r, load, setM) }] : cols;
  return <div className={"space-y-4" + (bg ? " rounded-2xl p-4 md:p-6 bg-cover bg-top" : "")} style={bg ? { backgroundImage: `linear-gradient(var(--veil),var(--veil)), url(${bg})` } : undefined}>
    {bg ? <div className="inline-block bg-white dark:bg-navy rounded-xl px-4 pt-3"><Title>{title}</Title></div> : <Title>{title}</Title>}
    <Card><form onSubmit={save} className="grid grid-cols-1 sm:grid-cols-3 gap-3 items-end">
      {fields.map(f => <Field key={f.k} f={f} value={form[f.k]} onChange={v => setForm({ ...form, [f.k]: v })} />)}
      <div className="flex gap-2"><Btn type="submit">{id ? "Update" : "Add"}</Btn>{id && <Btn type="button" variant="ghost" onClick={() => { setId(null); setForm({}); }}>Cancel</Btn>}</div></form>
      <div className="mt-2"><Msg m={m} /></div></Card>
    <Card>{searchable && <div className="mb-3 max-w-xs"><Input placeholder="Search by name, phone or last 4 digits" aria-label="Search" value={q} onChange={e => setQ(e.target.value)} /></div>}
      <Table cols={all} rows={rows} onRow={edit ? r => { setId(r.id); setForm({ ...r }); } : undefined} /></Card></div>;
}
