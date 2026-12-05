import { useEffect, useState } from "react";
import { api, err } from "../api";
import { Btn, Card, Input, Msg, Title } from "../ui";
const KEYS = [["salon_name", "Salon name"], ["phone", "Phone"], ["address", "Address"], ["receipt_footer", "Receipt footer"], ["currency", "Currency"]];
export default function SettingsPage() {
  const [s, setS] = useState({}), [m, setM] = useState(); useEffect(() => { api.get("/settings").then(r => setS(r.data)); }, []);
  const save = e => { e.preventDefault(); api.put("/settings", Object.fromEntries(KEYS.map(([k]) => [k, s[k] ?? ""]))).then(() => setM({ ok: 1, text: "Saved" })).catch(x => setM({ text: err(x) })); };
  return <div><Title>Salon settings</Title><Card><form onSubmit={save} className="grid sm:grid-cols-2 gap-3 max-w-2xl">{KEYS.map(([k, l]) => <label key={k} className="text-sm">{l}<Input value={s[k] ?? ""} onChange={e => setS({ ...s, [k]: e.target.value })} /></label>)}<Btn type="submit">Save settings</Btn></form><Msg m={m} /></Card></div>;
}
