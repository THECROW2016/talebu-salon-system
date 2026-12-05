from datetime import date
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import Staff, Attendance, Commission, SaleItem, Sale, now
from ..deps import require, audit
from .finance import bounds

router = APIRouter(prefix="/staff", tags=["staff"])

class StaffIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str | None = Field(default=None, pattern=r"^\+?\d{9,15}$")
    user_id: int | None = None
    commission_rate: Decimal = Field(default=Decimal(0), ge=0, le=100)
    is_active: bool = True

@router.post("", status_code=201)
def create(d: StaffIn, db: Session = Depends(get_db), u=Depends(require("staff.write"))):
    s = Staff(**d.model_dump()); db.add(s); db.flush(); audit(db, u, "create", "staff", s.id); db.commit(); return s

@router.get("")
def list_(db: Session = Depends(get_db), u=Depends(require("staff.read"))):
    return db.scalars(select(Staff).order_by(Staff.full_name)).all()

@router.put("/{sid}")
def update(sid: int, d: StaffIn, db: Session = Depends(get_db), u=Depends(require("staff.write"))):
    s = db.get(Staff, sid)
    if not s: raise HTTPException(404)
    for k, v in d.model_dump().items(): setattr(s, k, v)
    audit(db, u, "update", "staff", sid); db.commit(); return s

@router.post("/{sid}/clock-in", status_code=201)
def clock_in(sid: int, db: Session = Depends(get_db), u=Depends(require("attendance.write"))):
    if not db.get(Staff, sid): raise HTTPException(404)
    if db.scalar(select(Attendance).where(Attendance.staff_id == sid, Attendance.clock_out.is_(None))):
        raise HTTPException(409, "Already clocked in")
    a = Attendance(staff_id=sid); db.add(a); db.flush(); audit(db, u, "clock_in", "staff", sid); db.commit(); return a

@router.post("/{sid}/clock-out")
def clock_out(sid: int, db: Session = Depends(get_db), u=Depends(require("attendance.write"))):
    a = db.scalar(select(Attendance).where(Attendance.staff_id == sid, Attendance.clock_out.is_(None)))
    if not a: raise HTTPException(409, "Not clocked in")
    a.clock_out = now(); audit(db, u, "clock_out", "staff", sid); db.commit(); return a

@router.get("/{sid}/attendance")
def attendance(sid: int, db: Session = Depends(get_db), u=Depends(require("staff.read"))):
    rows = db.scalars(select(Attendance).where(Attendance.staff_id == sid).order_by(Attendance.id.desc()).limit(100)).all()
    return [{"id": r.id, "clock_in": r.clock_in, "clock_out": r.clock_out,
             "hours": round((r.clock_out - r.clock_in).total_seconds() / 3600, 2) if r.clock_out else None} for r in rows]

@router.get("/reports/commissions")
def commissions(period: str = "monthly", day: date | None = None, db: Session = Depends(get_db), u=Depends(require("reports.read"))):
    s, e = bounds(period, day or date.today())
    q = (select(Staff.id, Staff.full_name, func.sum(Commission.amount)).join(Commission, Commission.staff_id == Staff.id)
         .where(Commission.created_at >= s, Commission.created_at < e).group_by(Staff.id, Staff.full_name))
    return [{"staff_id": i, "name": n, "commission": c} for i, n, c in db.execute(q)]

@router.get("/reports/performance")
def performance(period: str = "monthly", day: date | None = None, db: Session = Depends(get_db), u=Depends(require("reports.read"))):
    s, e = bounds(period, day or date.today())
    q = (select(Staff.id, Staff.full_name, func.count(SaleItem.id), func.sum(SaleItem.qty * SaleItem.unit_price))
         .join(SaleItem, SaleItem.staff_id == Staff.id).join(Sale, Sale.id == SaleItem.sale_id)
         .where(Sale.created_at >= s, Sale.created_at < e).group_by(Staff.id, Staff.full_name))
    return [{"staff_id": i, "name": n, "services_done": c, "revenue": r} for i, n, c, r in db.execute(q)]
