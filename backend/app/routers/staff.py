from datetime import date, datetime
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import Staff, Attendance, Commission, SaleItem, Sale, Appointment, now
from ..deps import require, audit
from .finance import bounds, TZ

router = APIRouter(prefix="/staff", tags=["staff"])

class StaffIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str | None = Field(default=None, pattern=r"^\+?\d{9,15}$")
    user_id: int | None = None
    commission_rate: Decimal = Field(default=Decimal(0), ge=0, le=100)
    is_active: bool = True
    title: str = Field(default="Stylist", max_length=60)
    email: str | None = Field(default=None, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    work_days: list[int] = Field(default=[1, 2, 3, 4, 5, 6], min_length=1)
    shift_start: str = Field(default="08:00", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    shift_end: str = Field(default="18:00", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    skills: list[int] = []  # service ids; empty = every service

    @model_validator(mode="after")
    def _check(self):
        if any(d < 0 or d > 6 for d in self.work_days): raise ValueError("work_days must be 0 (Sunday) to 6 (Saturday)")
        if self.shift_end <= self.shift_start: raise ValueError("Shift end must be after shift start")
        return self

def _clean(d: StaffIn) -> dict:
    x = d.model_dump(); x["work_days"] = sorted(set(x["work_days"])); x["skills"] = sorted(set(x["skills"])); return x

@router.post("", status_code=201)
def create(d: StaffIn, db: Session = Depends(get_db), u=Depends(require("staff.write"))):
    if db.scalar(select(Staff).where(func.lower(Staff.full_name) == d.full_name.strip().lower())):
        raise HTTPException(409, "A staff member with that name already exists")
    s = Staff(**_clean(d)); db.add(s); db.flush(); audit(db, u, "create", "staff", s.id); db.commit(); return s

@router.get("")
def list_(db: Session = Depends(get_db), u=Depends(require("staff.read"))):
    return db.scalars(select(Staff).order_by(Staff.full_name)).all()

@router.put("/{sid}")
def update(sid: int, d: StaffIn, db: Session = Depends(get_db), u=Depends(require("staff.write"))):
    s = db.get(Staff, sid)
    if not s: raise HTTPException(404)
    if db.scalar(select(Staff).where(func.lower(Staff.full_name) == d.full_name.strip().lower(), Staff.id != sid)):
        raise HTTPException(409, "A staff member with that name already exists")
    if s.is_active and not d.is_active:
        up = db.scalar(select(func.count()).select_from(Appointment).where(Appointment.staff_id == sid, Appointment.status == "booked", Appointment.start_at >= now()))
        if up: raise HTTPException(409, f"{s.full_name} has {up} upcoming booking(s). Reschedule or cancel them first.")
        for a in db.scalars(select(Attendance).where(Attendance.staff_id == sid, Attendance.clock_out.is_(None))): a.clock_out = now()
    for k, v in _clean(d).items(): setattr(s, k, v)
    audit(db, u, "update", "staff", sid); db.commit(); return s

@router.post("/{sid}/clock-in", status_code=201)
def clock_in(sid: int, db: Session = Depends(get_db), u=Depends(require("attendance.write"))):
    st = db.get(Staff, sid)
    if not st: raise HTTPException(404)
    if not st.is_active: raise HTTPException(400, "Inactive staff cannot clock in")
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

@router.get("/reports/attendance-today")
def attendance_today(db: Session = Depends(get_db), u=Depends(require("staff.read"))):
    s, e = bounds("daily", datetime.now(TZ).date())
    rows = db.scalars(select(Attendance).where(((Attendance.clock_in >= s) & (Attendance.clock_in < e)) | Attendance.clock_out.is_(None))).all()
    return [{"staff_id": r.staff_id, "clock_in": r.clock_in, "clock_out": r.clock_out} for r in rows]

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
