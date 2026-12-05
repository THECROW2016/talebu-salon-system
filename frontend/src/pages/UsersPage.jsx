import { useEffect, useState } from "react";
import Resource from "../Resource";
import { api } from "../api";
export default function UsersPage() {
  const [roles, setRoles] = useState([]);
  useEffect(() => { api.get("/roles").then(r => setRoles(r.data.roles)); }, []);
  return <Resource title="Users" endpoint="/users" edit="patch" cols={[{ label: "Name", k: "full_name" }, { label: "Email", k: "email" }, { label: "Role", k: "role" }, { label: "Active", render: r => r.is_active ? "Yes" : "No" }]}
    fields={[{ k: "full_name", label: "Full name", req: 1 }, { k: "email", label: "Email (new users)", type: "email" }, { k: "password", label: "Password (min 10 chars)", type: "password" },
      { k: "role_id", label: "Role", type: "select", num: 1, opts: roles.map(r => [r.id, r.name]) }, { k: "is_active", label: "Active", type: "checkbox" }]} />;
}
