import Resource from "../Resource";
import { kes } from "../api";
export default function Services() {
  return <Resource title="Services" endpoint="/services" cols={[{ label: "Service", k: "name" }, { label: "Price", render: r => kes(r.price) }, { label: "Duration (min)", k: "duration_min" }, { label: "Active", render: r => r.is_active ? "Yes" : "No" }]}
    fields={[{ k: "name", label: "Name", req: 1 }, { k: "price", label: "Price (KES)", type: "number", req: 1 }, { k: "duration_min", label: "Duration (min)", type: "number", req: 1 }, { k: "is_active", label: "Active", type: "checkbox" }]} />;
}
