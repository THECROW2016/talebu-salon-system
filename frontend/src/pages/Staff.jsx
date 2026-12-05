import { useEffect, useState } from "react";
import Resource from "../Resource";
import { api, err, dt } from "../api";
import { useAuth } from "../auth";
import { Btn, Card, Table } from "../ui";
export default function Staff() {
  const { can } = useAuth(), [users, setUsers] = useState([]), [att, setAtt] = useState(), [msg, setMsg] = useState("");
  useEffect(() => { api.get("/users").then(r => setUsers(r.data)).catch(() => {}); }, []);
  const hist = async r => setAtt({ name: r.full_name, rows: (await api.get(`/staff/${r.id}/attendance`)).data });
  const clock = (r, kind, reload) => api.post(`/staff/${r.id}/${kind}`).then(() => { setMsg(`${r.full_name} clocked ${kind === "clock-in" ? "in" : "out"}`); reload(); hist(r); }).catch(e => setMsg(err(e)));
  return <div className="space-y-4"><Resource title="Staff" endpoint="/staff"
    cols={[{ label: "Name", k: "full_name" }, { label: "Phone", k: "phone" }, { label: "Commission %", k: "commission_rate" }, { label: "Login user", render: r => users.find(u => u.id === r.user_id)?.email || "" }, { label: "Active", render: r => r.is_active ? "Yes" : "No" }]}
    fields={[{ k: "full_name", label: "Full name", req: 1 }, { k: "phone", label: "Phone" }, { k: "commission_rate", label: "Commission %", type: "number" },
      ...(users.length ? [{ k: "user_id", label: "Login user (assigns role)", type: "select", num: 1, opts: users.map(u => [u.id, `${u.full_name} (${u.role})`]) }] : []), { k: "is_active", label: "Active", type: "checkbox" }]}
    rowActions={(r, reload) => can("attendance.write") && <span className="flex gap-1" onClick={e => e.stopPropagation()}><Btn variant="ghost" onClick={() => clock(r, "clock-in", reload)}>Clock in</Btn><Btn variant="ghost" onClick={() => clock(r, "clock-out", reload)}>Clock out</Btn><Btn variant="ghost" onClick={() => hist(r)}>Attendance</Btn></span>} />
    {msg && <p role="status" className="text-sm">{msg}</p>}
    {att && <Card><h2 className="font-medium mb-2">Attendance · {att.name}</h2><Table rows={att.rows} cols={[{ label: "In", render: r => dt(r.clock_in) }, { label: "Out", render: r => dt(r.clock_out) || "Still in" }, { label: "Hours", render: r => r.hours ?? "" }]} /></Card>}</div>;
}
