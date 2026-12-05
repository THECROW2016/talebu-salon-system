import Resource from "../Resource";
export default function Suppliers() {
  return <Resource title="Suppliers" endpoint="/suppliers" edit={false} cols={[{ label: "Supplier", k: "name" }, { label: "Phone", k: "phone" }]} fields={[{ k: "name", label: "Name", req: 1 }, { k: "phone", label: "Phone" }]} />;
}
