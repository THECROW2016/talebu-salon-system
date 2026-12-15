import time
from collections import defaultdict, deque
from datetime import date as _date, datetime as _dt, timedelta
from re import fullmatch

from fastapi import APIRouter, Depends, HTTPException, Request
import re
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Appointment, Client, Service, Staff, now
from ..availability import check_availability, ensure_free, TZ, OPEN_MIN, CLOSE_MIN
from ..config import settings

router = APIRouter(prefix="/public", tags=["public booking"])

_HITS: dict = defaultdict(deque)

def _rate_limit(request: Request) -> None:
    """At most PUBLIC_BOOKINGS_PER_HOUR booking attempts per visitor address per hour (kept in memory; use Redis if you run several instances)."""
    ip = request.client.host if request.client else "?"; q = _HITS[ip]; t = time.time()
    while q and t - q[0] > 3600: q.popleft()
    if len(q) >= settings.PUBLIC_BOOKINGS_PER_HOUR:
        raise HTTPException(429, "Too many booking attempts from your connection. Please try again later or call the salon.")
    q.append(t)


class BookingIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(pattern=r"^\+?\d{9,15}$")

    @field_validator("phone", mode="before")
    @classmethod
    def _tidy_phone(cls, v):
        return re.sub(r"[\s\-().]", "", v) if isinstance(v, str) else v
    email: str | None = Field(default=None, max_length=255)
    staff_id: int
    service_ids: list[int] = Field(min_length=1, max_length=8)
    start_at: object


@router.get("/catalog")
def catalog(db: Session = Depends(get_db)):
    services = db.scalars(
        select(Service).where(Service.is_active.is_(True)).order_by(Service.name)
    ).all()
    staff = db.scalars(
        select(Staff).where(Staff.is_active.is_(True)).order_by(Staff.full_name)
    ).all()
    return {
        "services": [
            {"id": s.id, "name": s.name, "price": s.price, "duration_min": s.duration_min}
            for s in services
        ],
        "staff": [{"id": s.id, "full_name": s.full_name} for s in staff],
    }


@router.get("/slots")
def free_slots(staff_id: int, date: _date, service_ids: str, db: Session = Depends(get_db)):
    """Start times (every 30 min) at which this stylist can be booked for these services: inside opening hours, their shift and
    working day, offering every service, not in the past, and not overlapping another booking."""
    ids = sorted({int(x) for x in service_ids.split(",") if x.strip().isdigit()})[:8]
    staff = db.get(Staff, staff_id)
    services = db.scalars(select(Service).where(Service.id.in_(ids), Service.is_active.is_(True))).all() if ids else []
    today = _dt.now(TZ).date()
    if not staff or not staff.is_active or len(services) != len(ids) or not ids or date < today or date > today + timedelta(days=90):
        return {"slots": []}
    dur = timedelta(minutes=sum(x.duration_min for x in services))
    day0 = _dt(date.year, date.month, date.day, tzinfo=TZ)
    busy = [(a.start_at, a.end_at) for a in db.scalars(select(Appointment).where(
        Appointment.staff_id == staff_id, Appointment.status.in_(("booked", "completed")),
        Appointment.start_at < day0 + timedelta(days=1), Appointment.end_at > day0)).all()]
    out = []
    for minute in range(OPEN_MIN, CLOSE_MIN, 30):
        start = day0 + timedelta(minutes=minute); end = start + dur
        if start <= now() + timedelta(minutes=30): continue
        try: check_availability(staff, start, end, services)
        except HTTPException: continue
        if any(start < b_end and end > b_start for b_start, b_end in busy): continue
        out.append(f"{minute // 60:02d}:{minute % 60:02d}")
    return {"slots": out}

@router.post("/bookings", status_code=201)
def create_booking(d: BookingIn, request: Request, db: Session = Depends(get_db)):
    _rate_limit(request)
    # Keep the public form from becoming an avenue to update an existing client profile.
    if d.email is not None and not fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", d.email):
        raise HTTPException(422, "Enter a valid email address")
    if len(set(d.service_ids)) != len(d.service_ids):
        raise HTTPException(422, "Choose each service only once")

    from datetime import datetime
    start = d.start_at
    if isinstance(start, str):
        try:
            start = datetime.fromisoformat(start.replace("Z", "+00:00"))
        except ValueError as exc:
            raise HTTPException(422, "Enter a valid appointment time") from exc
    if not isinstance(start, datetime) or start.tzinfo is None or start.utcoffset() is None:
        raise HTTPException(422, "Appointment time must include a timezone")
    if start <= now() or start > now() + timedelta(days=90):
        raise HTTPException(400, "Choose a time in the next 90 days")

    staff = db.get(Staff, d.staff_id)
    if not staff or not staff.is_active:
        raise HTTPException(404, "Staff member not found")
    services = db.scalars(
        select(Service).where(Service.id.in_(d.service_ids), Service.is_active.is_(True))
    ).all()
    if len(services) != len(d.service_ids):
        raise HTTPException(400, "One or more selected services are unavailable")

    end = start + timedelta(minutes=sum(s.duration_min for s in services))
    check_availability(staff, start, end, services)
    ensure_free(db, staff.id, start, end, message="That time is no longer available. Please choose another time.")

    client = db.scalar(select(Client).where(Client.phone == d.phone))
    if not client:
        try:
            with db.begin_nested():   # savepoint: a duplicate-phone race must not undo the stylist lock or the rest of this booking
                client = Client(full_name=d.full_name.strip(), phone=d.phone, email=d.email)
                db.add(client)
                db.flush()
        except IntegrityError:
            client = db.scalar(select(Client).where(Client.phone == d.phone))
            if not client: raise HTTPException(409, "Please try again")

    appointment = Appointment(
        client_id=client.id,
        staff_id=staff.id,
        start_at=start,
        end_at=end,
        services=services,
    )
    db.add(appointment)
    db.commit()
    db.refresh(appointment)
    return {
        "id": appointment.id,
        "status": appointment.status,
        "start_at": appointment.start_at,
        "end_at": appointment.end_at,
        "services": [s.name for s in services],
        "staff_name": staff.full_name,
    }
