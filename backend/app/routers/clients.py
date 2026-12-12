from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
import re
from sqlalchemy import select, or_
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import Client, Wallet, WalletTxn, Appointment, Sale
from ..deps import require, audit
from ..services import post_wallet, get_or_create_wallet
from ..crypto import phone_indexes, norm_phone

router = APIRouter(prefix="/clients", tags=["clients"])

class ClientIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(pattern=r"^\+?\d{9,15}$")
    email: str | None = None
    notes: str | None = None

    @field_validator("phone", mode="before")
    @classmethod
    def _tidy_phone(cls, v):  # accept "0712 345 678", "+254-712-345-678", "(0712) 345678"
        return re.sub(r"[\s\-().]", "", v) if isinstance(v, str) else v

class WalletOp(BaseModel):
    kind: str = Field(pattern="^(deposit|deduct|refund)$")
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    reference: str | None = None
    note: str | None = None

def client_out(c: Client) -> dict:
    return {"id": c.id, "full_name": c.full_name, "phone": c.phone, "email": c.email, "notes": c.notes, "created_at": c.created_at}

@router.post("", status_code=201)
def create(d: ClientIn, db: Session = Depends(get_db), u=Depends(require("clients.write"))):
    idx, tail = phone_indexes(d.phone)
    if db.scalar(select(Client).where(Client.phone_idx == idx)):
        raise HTTPException(409, "Phone already registered")
    c = Client(**d.model_dump(), phone_idx=idx, phone_tail=tail); db.add(c); db.flush()
    get_or_create_wallet(db, c.id)
    audit(db, u, "create", "client", c.id); db.commit()
    return client_out(c)

@router.get("")
def search(q: str = "", db: Session = Depends(get_db), u=Depends(require("clients.read"))):
    """Find by name (partial), full phone number (any format), or the last 4 digits. Phones are encrypted, so partial numbers cannot be searched."""
    stmt = select(Client).order_by(Client.full_name).limit(50)
    q = q.strip()
    if q:
        conds = [Client.full_name.ilike(f"%{q}%")]
        digits = re.sub(r"\D", "", q)
        if len(digits) >= 9: conds.append(Client.phone_idx == phone_indexes(q)[0])
        elif len(digits) == 4: conds.append(Client.phone_tail == phone_indexes(digits)[1])
        stmt = stmt.where(or_(*conds))
    return [client_out(c) for c in db.scalars(stmt).all()]

@router.put("/{cid}")
def update(cid: int, d: ClientIn, db: Session = Depends(get_db), u=Depends(require("clients.write"))):
    c = db.get(Client, cid)
    if not c: raise HTTPException(404)
    idx, tail = phone_indexes(d.phone)
    if db.scalar(select(Client).where(Client.phone_idx == idx, Client.id != cid)):
        raise HTTPException(409, "Phone already registered")
    for k, v in d.model_dump().items(): setattr(c, k, v)
    c.phone_idx, c.phone_tail = idx, tail
    audit(db, u, "update", "client", cid); db.commit()
    return client_out(c)

@router.get("/{cid}")
def profile(cid: int, db: Session = Depends(get_db), u=Depends(require("clients.read"))):
    c = db.get(Client, cid)
    if not c: raise HTTPException(404)
    w = get_or_create_wallet(db, cid); db.commit()
    appts = db.scalars(select(Appointment).where(Appointment.client_id == cid)
                       .order_by(Appointment.start_at.desc()).limit(50)).all()
    sales = db.scalars(select(Sale).where(Sale.client_id == cid)
                       .order_by(Sale.created_at.desc()).limit(50)).all()
    return {"client": client_out(c), "wallet_balance": w.balance, "appointments": appts,
            "purchases": [{"id": s.id, "receipt_no": s.receipt_no, "total": s.total,
                           "created_at": s.created_at} for s in sales]}

@router.get("/{cid}/wallet")
def ledger(cid: int, db: Session = Depends(get_db), u=Depends(require("wallet.read"))):
    w = get_or_create_wallet(db, cid)
    txns = db.scalars(select(WalletTxn).where(WalletTxn.wallet_id == w.id)
                      .order_by(WalletTxn.id.desc()).limit(200)).all()
    return {"balance": w.balance, "transactions": txns}

@router.post("/{cid}/wallet", status_code=201)
def wallet_op(cid: int, d: WalletOp, db: Session = Depends(get_db), u=Depends(require("wallet.write"))):
    t = post_wallet(db, cid, d.kind, d.amount, u.id, d.reference, d.note)
    audit(db, u, f"wallet_{d.kind}", "client", cid, {"amount": str(d.amount)}); db.commit()
    return t
