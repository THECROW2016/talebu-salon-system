import { useEffect, useState } from "react";
import { api, err } from "../api";
import { Btn, Card, Input, Msg, Title } from "../ui";
export default function Roles() {
  const [d, setD] = useState({ roles: [], available_permissions: [] }), [m, setM] = useState(), [name, setName] = useState("");
  const load = () => api.get("/roles").then(r => setD(r.data)); useEffect(() => { load(); }, []);
  const save = r => api.put(`/roles/${r.id}`, { name: r.name, permissions: r.permissions }).then(() => setM({ ok: 1, text: `${r.name} saved` })).catch(e => setM({ text: err(e) }));
  const toggle = (r, p) => setD({ ...d, roles: d.roles.map(x => x.id === r.id ? { ...x, permissions: x.permissions.includes(p) ? x.permissions.filter(y => y !== p) : [...x.permissions, p] } : x) });
  const add = e => { e.preventDefault(); api.post("/roles", { name, permissions: [] }).then(() => { setName(""); load(); }).catch(x => setM({ text: err(x) })); };
  return <div className="space-y-4"><Title>Roles and permissions</Title><Msg m={m} />
    {d.roles.map(r => <Card key={r.id}><h2 className="font-medium">{r.name}</h2>
      {r.name === "Admin" ? <p className="text-sm text-neutral-500">Full access (fixed).</p> : <><div className="flex flex-wrap gap-x-4 gap-y-1 my-2">{d.available_permissions.map(p => <label key={p} className="text-sm flex gap-1 items-center"><input type="checkbox" checked={r.permissions.includes(p)} onChange={() => toggle(r, p)} />{p}</label>)}</div><Btn onClick={() => save(r)}>Save</Btn></>}</Card>)}
    <Card><form onSubmit={add} className="flex gap-2 max-w-md"><Input placeholder="New role name" aria-label="New role name" required value={name} onChange={e => setName(e.target.value)} /><Btn type="submit">Add role</Btn></form></Card></div>;
}
