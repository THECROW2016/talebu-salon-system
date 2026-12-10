from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import Appointment, Service, Client, Staff
from ..deps import require, audit
from ..availability import check_availability

router = APIRouter(prefix="/appointments", tags=["appointments"])

class ApptIn(BaseModel):
    client_id: int
    staff_id: int
    service_ids: list[int] = Field(min_length=1)
    start_at: datetime

class Reschedule(BaseModel):
    start_at: datetime
    staff_id: int | None = None

def _check_conflict(db, staff_id, start, end, exclude_id=None):
    stmt = select(Appointment).where(Appointment.staff_id == staff_id,
        Appointment.status.in_(("booked", "completed")), Appointment.start_at < end, Appointment.end_at > start)
    if exclude_id: stmt = stmt.where(Appointment.id != exclude_id)
    if db.scalar(stmt.with_for_update()):
        raise HTTPException(409, "Staff member already booked in that time slot")

@router.post("", status_code=201)
def create(d: ApptIn, db: Session = Depends(get_db), u=Depends(require("appointments.write"))):
    if d.start_at.tzinfo is None: raise HTTPException(400, "start_at must include timezone")
    if not db.get(Client, d.client_id) or not db.get(Staff, d.staff_id): raise HTTPException(404, "Client or staff not found")
    svcs = db.scalars(select(Service).where(Service.id.in_(d.service_ids), Service.is_active)).all()
    if len(svcs) != len(set(d.service_ids)): raise HTTPException(400, "Invalid service selected")
    end = d.start_at + timedelta(minutes=sum(s.duration_min for s in svcs))
    check_availability(db.get(Staff, d.staff_id), d.start_at, end, svcs)
    _check_conflict(db, d.staff_id, d.start_at, end)
    a = Appointment(client_id=d.client_id, staff_id=d.staff_id, start_at=d.start_at, end_at=end, services=svcs)
    db.add(a); db.flush(); audit(db, u, "create", "appointment", a.id); db.commit()
    return a

@router.get("")
def list_(day: datetime | None = None, db: Session = Depends(get_db), u=Depends(require("appointments.read"))):
    stmt = select(Appointment).order_by(Appointment.start_at)
    if day: stmt = stmt.where(Appointment.start_at >= day, Appointment.start_at < day + timedelta(days=1))
    rows = db.scalars(stmt.limit(500)).all()
    cn = {c.id: c.full_name for c in db.scalars(select(Client).where(Client.id.in_({a.client_id for a in rows})))} if rows else {}
    sn = {x.id: x.full_name for x in db.scalars(select(Staff))}
    return [{"id": a.id, "client_id": a.client_id, "client_name": cn.get(a.client_id), "staff_id": a.staff_id,
             "staff_name": sn.get(a.staff_id), "start_at": a.start_at, "end_at": a.end_at, "status": a.status,
             "services": [x.name for x in a.services]} for a in rows]

@router.post("/{aid}/reschedule")
def reschedule(aid: int, d: Reschedule, db: Session = Depends(get_db), u=Depends(require("appointments.write"))):
    a = db.get(Appointment, aid)
    if not a or a.status != "booked": raise HTTPException(404, "Open appointment not found")
    dur = a.end_at - a.start_at; staff = d.staff_id or a.staff_id
    st = db.get(Staff, staff)
    if not st: raise HTTPException(404, "Staff not found")
    check_availability(st, d.start_at, d.start_at + dur, a.services)
    _check_conflict(db, staff, d.start_at, d.start_at + dur, exclude_id=aid)
    a.start_at, a.end_at, a.staff_id = d.start_at, d.start_at + dur, staff
    audit(db, u, "reschedule", "appointment", aid); db.commit()
    return a

@router.post("/{aid}/status/{status}")
def set_status(aid: int, status: str, db: Session = Depends(get_db), u=Depends(require("appointments.write"))):
    if status not in ("completed", "cancelled", "no_show"): raise HTTPException(400, "Invalid status")
    a = db.get(Appointment, aid)
    if not a or a.status != "booked": raise HTTPException(404, "Open appointment not found")
    a.status = status; audit(db, u, status, "appointment", aid); db.commit()
    return a
