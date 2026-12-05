import secrets
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import (Sale, SaleItem, Payment, Service, Product, StockMovement, Staff, Commission, now)
from ..deps import require, audit, has_perm
from ..services import post_wallet

router = APIRouter(prefix="/pos", tags=["pos"])
Amt = Decimal

class ItemIn(BaseModel):
    service_id: int | None = None
    product_id: int | None = None
    staff_id: int | None = None
    qty: int = Field(default=1, ge=1, le=100)

class PayIn(BaseModel):
    method: str = Field(pattern="^(cash|mpesa|card|wallet)$")
    amount: Amt = Field(gt=0, max_digits=12, decimal_places=2)
    reference: str | None = None

class SaleIn(BaseModel):
    client_id: int | None = None
    items: list[ItemIn] = Field(min_length=1)
    discount: Amt = Field(default=Amt(0), ge=0, max_digits=12, decimal_places=2)
    payments: list[PayIn] = Field(min_length=1)

@router.post("/sales", status_code=201)
def create_sale(d: SaleIn, db: Session = Depends(get_db), u=Depends(require("pos.sell"))):
    if d.discount > 0 and not has_perm(u, "pos.discount"):
        raise HTTPException(403, "Missing permission: pos.discount")
    sale = Sale(receipt_no=f"RC{now():%y%m%d}-{secrets.token_hex(3).upper()}", client_id=d.client_id,
                cashier_id=u.id, subtotal=0, discount=d.discount, total=0)
    subtotal, comm_by_staff = Amt(0), {}
    for it in d.items:
        if bool(it.service_id) == bool(it.product_id):
            raise HTTPException(400, "Each item needs exactly one of service_id/product_id")
        if it.service_id:
            s = db.get(Service, it.service_id)
            if not s or not s.is_active: raise HTTPException(400, "Invalid service")
            desc, price = s.name, s.price
            if it.staff_id:
                st = db.get(Staff, it.staff_id)
                if not st: raise HTTPException(400, "Invalid staff")
                comm_by_staff[st.id] = comm_by_staff.get(st.id, Amt(0)) + price * it.qty * st.commission_rate / 100
        else:
            p = db.scalar(select(Product).where(Product.id == it.product_id).with_for_update())
            if not p: raise HTTPException(400, "Invalid product")
            if p.stock < it.qty: raise HTTPException(400, f"Insufficient stock: {p.name}")
            p.stock -= it.qty; desc, price = p.name, p.price
            db.add(StockMovement(product_id=p.id, qty_change=-it.qty, reason="sale", reference=sale.receipt_no))
        subtotal += price * it.qty
        sale.items.append(SaleItem(service_id=it.service_id, product_id=it.product_id, staff_id=it.staff_id,
                                   description=desc, qty=it.qty, unit_price=price))
    if d.discount > subtotal: raise HTTPException(400, "Discount exceeds subtotal")
    sale.subtotal, sale.total = subtotal, subtotal - d.discount
    if sum(p.amount for p in d.payments) != sale.total:
        raise HTTPException(400, f"Payments must sum to total {sale.total} KES")
    db.add(sale); db.flush()
    for p in d.payments:
        if p.method == "wallet":
            if not d.client_id: raise HTTPException(400, "Wallet payment requires a client")
            post_wallet(db, d.client_id, "deduct", p.amount, u.id, reference=sale.receipt_no, note="POS sale")
        sale.payments.append(Payment(method=p.method, amount=p.amount, reference=p.reference))
    for sid, amt in comm_by_staff.items():
        db.add(Commission(staff_id=sid, sale_id=sale.id, amount=amt.quantize(Amt("0.01"))))
    audit(db, u, "sale", "sale", sale.id, {"total": str(sale.total)}); db.commit()
    return receipt(sale)

def receipt(s: Sale):
    return {"receipt_no": s.receipt_no, "currency": "KES", "date": s.created_at,
            "items": [{"description": i.description, "qty": i.qty, "unit_price": i.unit_price} for i in s.items],
            "subtotal": s.subtotal, "discount": s.discount, "total": s.total,
            "payments": [{"method": p.method, "amount": p.amount, "reference": p.reference} for p in s.payments]}

@router.get("/sales/{sid}/receipt")
def get_receipt(sid: int, db: Session = Depends(get_db), u=Depends(require("pos.sell"))):
    s = db.get(Sale, sid)
    if not s: raise HTTPException(404)
    return receipt(s)
