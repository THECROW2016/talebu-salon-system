import Resource from "../Resource";
import { kes, dt } from "../api";
export default function Expenses() {
  return <Resource title="Expenses (this month)" endpoint="/expenses" edit={false} params={{ period: "monthly" }} cols={[{ label: "Date", render: r => dt(r.incurred_on) }, { label: "Category", k: "category" }, { label: "Amount", render: r => kes(r.amount) }, { label: "Description", k: "description" }]}
    fields={[{ k: "category", label: "Category (Rent, Power…)", req: 1 }, { k: "amount", label: "Amount (KES)", type: "number", req: 1 }, { k: "description", label: "Description" }]} />;
}
