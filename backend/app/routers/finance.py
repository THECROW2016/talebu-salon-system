import json
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import Expense, Sale, SaleItem, Payment, Product, Commission, Appointment, Client, Service, SalonSetting, now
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
    n = db.scalar(select(func.count()).select_from(Sale).where(Sale.created_at >= s, Sale.created_at < e)) or 0
    return {"currency": "KES", "from": s, "to": e, "sales_count": n, "revenue": rev, "cost_of_goods": cogs, "commissions": comm,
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

CATEGORIES = ["Rent", "Utilities", "Salaries", "Marketing", "Transport", "Supplies", "Other"]
DEFAULT_BUDGETS = {"Rent": 40000, "Utilities": 15000, "Salaries": 90000, "Marketing": 10000, "Transport": 8000, "Supplies": 12000, "Other": 8000}
METHODS = ("Cash", "M-Pesa", "Card", "Bank")

class ExpenseIn(BaseModel):
    category: str
    amount: Decimal = Field(gt=0, le=10_000_000, max_digits=12, decimal_places=2)
    description: str | None = Field(default=None, max_length=255)
    method: str = "Cash"
    incurred_on: datetime | None = None

    @model_validator(mode="after")
    def _check(self):
        if self.category not in CATEGORIES: raise ValueError(f"category must be one of {CATEGORIES}")
        if self.method not in METHODS: raise ValueError(f"method must be one of {METHODS}")
        if self.incurred_on is not None:
            if self.incurred_on.tzinfo is None: self.incurred_on = self.incurred_on.replace(tzinfo=TZ)  # naive times are Nairobi time
            if self.incurred_on > now() + timedelta(minutes=5): raise ValueError("The date cannot be in the future")
        return self

def _exp_out(x): return {"id": x.id, "category": x.category, "amount": x.amount, "description": x.description, "method": x.method or "Cash", "incurred_on": x.incurred_on}

@router.get("/expenses/meta")
def expense_meta(db: Session = Depends(get_db), u=Depends(require("expenses.read"))):
    row = db.get(SalonSetting, "budgets")
    budgets = {**DEFAULT_BUDGETS, **(json.loads(row.value) if row else {})}
    return {"categories": CATEGORIES, "methods": METHODS, "budgets": budgets}

@router.put("/expenses/budgets")
def set_budgets(d: dict[str, Decimal], db: Session = Depends(get_db), u=Depends(require("expenses.write"))):
    if bad := set(d) - set(CATEGORIES): raise HTTPException(400, f"Unknown categories: {sorted(bad)}")
    if any(v < 0 for v in d.values()): raise HTTPException(400, "Budgets cannot be negative")
    row = db.get(SalonSetting, "budgets"); cur = json.loads(row.value) if row else {}
    cur.update({k: float(v) for k, v in d.items()})
    if row: row.value = json.dumps(cur)
    else: db.add(SalonSetting(key="budgets", value=json.dumps(cur)))
    audit(db, u, "update", "budgets", detail={k: str(v) for k, v in d.items()}); db.commit(); return {**DEFAULT_BUDGETS, **cur}

@router.post("/expenses", status_code=201)
def add_expense(d: ExpenseIn, db: Session = Depends(get_db), u=Depends(require("expenses.write"))):
    x = Expense(category=d.category, amount=d.amount, description=d.description, method=d.method, **({"incurred_on": d.incurred_on} if d.incurred_on else {}))
    db.add(x); db.flush(); audit(db, u, "create", "expense", x.id, {"amount": str(d.amount), "category": d.category}); db.commit(); return _exp_out(x)

@router.put("/expenses/{eid}")
def edit_expense(eid: int, d: ExpenseIn, db: Session = Depends(get_db), u=Depends(require("expenses.write"))):
    x = db.get(Expense, eid)
    if not x: raise HTTPException(404)
    x.category, x.amount, x.description, x.method = d.category, d.amount, d.description, d.method
    if d.incurred_on: x.incurred_on = d.incurred_on
    audit(db, u, "update", "expense", eid, {"amount": str(d.amount), "category": d.category}); db.commit(); return _exp_out(x)

@router.delete("/expenses/{eid}")
def delete_expense(eid: int, db: Session = Depends(get_db), u=Depends(require("expenses.write"))):
    x = db.get(Expense, eid)
    if not x: raise HTTPException(404)
    audit(db, u, "delete", "expense", eid, {"amount": str(x.amount), "category": x.category}); db.delete(x); db.commit(); return {"deleted": eid}

@router.get("/expenses")
def expenses(period: str = "monthly", day: date | None = None, db: Session = Depends(get_db), u=Depends(require("expenses.read"))):
    s, e = bounds(period, day or datetime.now(TZ).date())
    rows = db.scalars(select(Expense).where(Expense.incurred_on >= s, Expense.incurred_on < e).order_by(Expense.incurred_on.desc(), Expense.id.desc())).all()
    return [_exp_out(x) for x in rows]

@router.get("/reports/series")
def series(start: date, end: date, db: Session = Depends(get_db), u=Depends(require("reports.read"))):
    """Per-day revenue, expenses and profit for start <= day <= end (max 62 days)."""
    if end < start or (end - start).days > 61: raise HTTPException(400, "Choose a range of at most 62 days")
    out, d = [], start
    while d <= end:
        r = summary_for(db, *bounds("daily", d))
        out.append({"date": d.isoformat(), "revenue": r["revenue"], "expenses": r["expenses"], "profit": r["profit"]}); d += timedelta(days=1)
    return out

@router.get("/reports/services")
def service_sales(period: str = "monthly", day: date | None = None, db: Session = Depends(get_db), u=Depends(require("reports.read"))):
    s, e = bounds(period, day or datetime.now(TZ).date())
    q = (select(Service.id, Service.name, func.sum(SaleItem.qty), func.sum(SaleItem.qty * SaleItem.unit_price))
         .join(SaleItem, SaleItem.service_id == Service.id).join(Sale, Sale.id == SaleItem.sale_id)
         .where(Sale.created_at >= s, Sale.created_at < e).group_by(Service.id, Service.name))
    return sorted([{"service_id": i, "name": n, "count": int(c), "revenue": r} for i, n, c, r in db.execute(q)], key=lambda x: -x["revenue"])

@router.get("/sales")
def sales(period: str = "daily", day: date | None = None, db: Session = Depends(get_db), u=Depends(require("pos.sell"))):
    s, e = bounds(period, day or datetime.now(TZ).date())
    rows = db.scalars(select(Sale).where(Sale.created_at >= s, Sale.created_at < e).order_by(Sale.id.desc()).limit(500)).all()
    return [{"id": r.id, "receipt_no": r.receipt_no, "total": r.total, "created_at": r.created_at} for r in rows]
