import { useEffect, useState } from "react";
import Resource from "../Resource";
import { api, err, kes, dt } from "../api";
import { useAuth } from "../auth";
import { Btn, Card, Table, Msg } from "../ui";
export default function Inventory() {
  const { can } = useAuth(), [mv, setMv] = useState([]), [prods, setProds] = useState([]), [sup, setSup] = useState([]), [low, setLow] = useState([]), [m, setM] = useState(), [k, setK] = useState(0);
  useEffect(() => { api.get("/inventory/movements").then(r => setMv(r.data)); api.get("/products").then(r => setProds(r.data)); api.get("/inventory/low-stock").then(r => setLow(r.data)); api.get("/suppliers").then(r => setSup(r.data)); }, [k]);
  const run = p => p.then(() => { setM({ ok: 1, text: "Stock updated" }); setK(k + 1); }).catch(e => setM({ text: err(e) }));
  const restock = (r) => { const qty = +prompt(`Units received for ${r.name}?`), cost = prompt("Unit cost (KES)?", r.cost); if (!qty || cost === null) return;
    const s = sup.length ? prompt("Supplier ID (blank for none):\n" + sup.map(x => `${x.id} = ${x.name}`).join("\n")) : ""; run(api.post("/inventory/purchase", { product_id: r.id, qty, unit_cost: cost, supplier_id: s ? +s : null })); };
  const adjust = r => { const c = +prompt(`Stock change for ${r.name} (e.g. -2 for damaged)?`), note = prompt("Reason?"); if (c && note) run(api.post("/inventory/adjust", { product_id: r.id, qty_change: c, note })); };
  return <div className="space-y-4">
    {low.length > 0 && <div role="alert" className="rounded-xl bg-brand text-navy p-3 text-sm"><b>Low stock:</b> {low.map(p => `${p.name} (${p.stock})`).join(", ")}</div>}
    <Resource key={k} title="Products and stock" endpoint="/products" cols={[{ label: "Product", k: "name" }, { label: "SKU", k: "sku" }, { label: "Price", render: r => kes(r.price) }, { label: "Cost", render: r => kes(r.cost) }, { label: "Stock", k: "stock" }, { label: "Alert at", k: "low_stock_threshold" }]}
      fields={[{ k: "name", label: "Name", req: 1 }, { k: "sku", label: "SKU" }, { k: "price", label: "Price (KES)", type: "number", req: 1 }, { k: "cost", label: "Cost (KES)", type: "number" }, { k: "low_stock_threshold", label: "Low-stock alert level", type: "number" }]}
      rowActions={r => can("inventory.write") && <span className="flex gap-1" onClick={e => e.stopPropagation()}><Btn variant="ghost" onClick={() => restock(r)}>Record purchase</Btn><Btn variant="ghost" onClick={() => adjust(r)}>Adjust</Btn></span>} />
    <Msg m={m} />
    <Card><h2 className="font-medium mb-2">Stock movements</h2><Table rows={mv} cols={[{ label: "Date", render: r => dt(r.created_at) }, { label: "Product", render: r => prods.find(p => p.id === r.product_id)?.name }, { label: "Change", k: "qty_change" }, { label: "Reason", k: "reason" }, { label: "Reference", k: "reference" }]} /></Card></div>;
}
