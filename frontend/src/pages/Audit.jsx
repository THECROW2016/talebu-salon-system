import { useEffect, useState } from "react";
import { api, dt } from "../api";
import { Card, Table, Title } from "../ui";
export default function Audit() {
  const [rows, setRows] = useState([]); useEffect(() => { api.get("/audit-logs", { params: { limit: 300 } }).then(r => setRows(r.data)); }, []);
  return <div><Title>Audit logs</Title><Card><Table rows={rows} cols={[{ label: "When", render: r => dt(r.created_at) }, { label: "User ID", k: "user_id" }, { label: "Action", k: "action" }, { label: "Entity", k: "entity" }, { label: "Ref", k: "entity_id" }, { label: "Detail", render: r => r.detail ? JSON.stringify(r.detail) : "" }]} /></Card></div>;
}
