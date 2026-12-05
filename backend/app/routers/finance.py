from datetime import date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import Expense, Sale, SaleItem, Payment, Product, Commission, Appointment, Client, now
from ..deps import require, audit

TZ = ZoneInfo("Africa/Nairobi")
router = APIRouter(tags=["finance"])

def bounds(period: str, day: date):
    if period == "daily": s, e = day, day + timedelta(days=1)
    elif period == "weekly": s = day - timedelta(days=day.weekday()); e = s + timedelta(days=7)
    elif period == "monthly":
        s = day.replace(day=1); e = (s + timedelta(days=32)).replace(day=1)
    else: raise HTTPException(400, "period must be daily, weekly or monthly")
    return datetime.combine(s, time.min, TZ), datetime.combine(e, time.min, TZ)

def _sum(db, col, *conds): return db.scalar(select(func.coalesce(func.sum(col), 0)).where(*conds)) or Decimal(0)

def summary_for(db: Session, s, e):
    rev = _sum(db, Sale.total, Sale.created_at >= s, Sale.created_at < e)
    cogs = db.scalar(select(func.coalesce(func.sum(SaleItem.qty * Product.cost), 0))
                     .join(Product, Product.id == SaleItem.product_id).join(Sale, Sale.id == SaleItem.sale_id)
                     .where(Sale.created_at >= s, Sale.created_at < e)) or Decimal(0)
    comm = _sum(db, Commission.amount, Commission.created_at >= s, Commission.created_at < e)
    exp = _sum(db, Expense.amount, Expense.incurred_on >= s, Expense.incurred_on < e)
    methods = db.execute(select(Payment.method, func.sum(Payment.amount)).join(Sale, Sale.id == Payment.sale_id)
                         .where(Sale.created_at >= s, Sale.created_at < e).group_by(Payment.method)).all()
    return {"currency": "KES", "from": s, "to": e, "revenue": rev, "cost_of_goods": cogs, "commissions": comm,
            "expenses": exp, "profit": rev - cogs - comm - exp, "by_payment_method": {m: a for m, a in methods}}

@router.get("/reports/summary")
def summary(period: str = "daily", day: date | None = None, db: Session = Depends(get_db), u=Depends(require("reports.read"))):
    s, e = bounds(period, day or datetime.now(TZ).date()); return summary_for(db, s, e)

@router.get("/reports/dashboard")
def dashboard(db: Session = Depends(get_db), u=Depends(require("reports.read"))):
    s, e = bounds("daily", datetime.now(TZ).date())
    return {**summary_for(db, s, e),
            "appointments_today": db.scalar(select(func.count()).select_from(Appointment).where(Appointment.start_at >= s, Appointment.start_at < e)),
            "low_stock_items": db.scalar(select(func.count()).select_from(Product).where(Product.stock <= Product.low_stock_threshold)),
            "clients": db.scalar(select(func.count()).select_from(Client))}

@router.get("/reports/trend")
def trend(days: int = 7, db: Session = Depends(get_db), u=Depends(require("reports.read"))):
    today, out = datetime.now(TZ).date(), []
    for i in range(min(max(days, 1), 31) - 1, -1, -1):
        d = today - timedelta(days=i); r = summary_for(db, *bounds("daily", d))
        out.append({"date": d.isoformat(), "revenue": r["revenue"], "expenses": r["expenses"], "profit": r["profit"]})
    return out

@router.get("/reports/product-sales")
def product_sales(period: str = "monthly", day: date | None = None, db: Session = Depends(get_db), u=Depends(require("reports.read"))):
    s, e = bounds(period, day or datetime.now(TZ).date())
    q = (select(Product.id, Product.name, func.sum(SaleItem.qty), func.sum(SaleItem.qty * SaleItem.unit_price))
         .join(SaleItem, SaleItem.product_id == Product.id).join(Sale, Sale.id == SaleItem.sale_id)
         .where(Sale.created_at >= s, Sale.created_at < e).group_by(Product.id, Product.name))
    return [{"product_id": i, "name": n, "units": int(c), "revenue": r} for i, n, c, r in db.execute(q)]

class ExpenseIn(BaseModel):
    category: str = Field(min_length=2, max_length=60)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    description: str | None = Field(default=None, max_length=255)
    incurred_on: datetime | None = None

@router.post("/expenses", status_code=201)
def add_expense(d: ExpenseIn, db: Session = Depends(get_db), u=Depends(require("expenses.write"))):
    x = Expense(**d.model_dump(exclude_none=True)); db.add(x); db.flush()
    audit(db, u, "create", "expense", x.id, {"amount": str(d.amount)}); db.commit(); return x

@router.get("/expenses")
def expenses(period: str = "monthly", day: date | None = None, db: Session = Depends(get_db), u=Depends(require("expenses.read"))):
    s, e = bounds(period, day or datetime.now(TZ).date())
    return db.scalars(select(Expense).where(Expense.incurred_on >= s, Expense.incurred_on < e).order_by(Expense.incurred_on.desc())).all()

@router.get("/sales")
def sales(period: str = "daily", day: date | None = None, db: Session = Depends(get_db), u=Depends(require("pos.sell"))):
    s, e = bounds(period, day or datetime.now(TZ).date())
    rows = db.scalars(select(Sale).where(Sale.created_at >= s, Sale.created_at < e).order_by(Sale.id.desc()).limit(500)).all()
    return [{"id": r.id, "receipt_no": r.receipt_no, "total": r.total, "created_at": r.created_at} for r in rows]
