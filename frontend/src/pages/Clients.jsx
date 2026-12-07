import { Link } from "react-router-dom";
import Resource from "../Resource";
export default function Clients() {
  return <Resource title="Clients" endpoint="/clients" searchable bg="/clients-bg.jpg"
    cols={[{ label: "Name", render: r => <Link className="underline" onClick={e => e.stopPropagation()} to={`/clients/${r.id}`}>{r.full_name}</Link> }, { label: "Phone", k: "phone" }, { label: "Email", k: "email" }]}
    fields={[{ k: "full_name", label: "Full name", req: 1 }, { k: "phone", label: "Phone (e.g. 0712345678)", req: 1 }, { k: "email", label: "Email" }, { k: "notes", label: "Notes" }]} />;
}
