from datetime import timedelta
from re import fullmatch

from fastapi import APIRouter, Depends, HTTPException, Request
import re
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Appointment, Client, Service, Staff, now
from ..availability import check_availability
from ..crypto import phone_indexes

router = APIRouter(prefix="/public", tags=["public booking"])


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


@router.post("/bookings", status_code=201)
def create_booking(d: BookingIn, request: Request, db: Session = Depends(get_db)):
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
    conflict = db.scalar(
        select(Appointment.id).where(
            Appointment.staff_id == staff.id,
            Appointment.status == "booked",
            Appointment.start_at < end,
            Appointment.end_at > start,
        )
    )
    if conflict:
        raise HTTPException(409, "That time is no longer available. Please choose another time.")

    idx, tail = phone_indexes(d.phone)
    client = db.scalar(select(Client).where(Client.phone_idx == idx))
    if not client:
        client = Client(full_name=d.full_name.strip(), phone=d.phone, email=d.email, phone_idx=idx, phone_tail=tail)
        db.add(client)
        db.flush()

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
