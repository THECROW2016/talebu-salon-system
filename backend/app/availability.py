"""Rules shared by staff-side and public booking."""
from datetime import datetime
from zoneinfo import ZoneInfo
from fastapi import HTTPException

TZ = ZoneInfo("Africa/Nairobi")
OPEN_MIN, CLOSE_MIN = 8 * 60, 20 * 60  # salon opening hours 08:00 - 20:00
DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]

def _mins(hhmm: str) -> int:
    h, m = hhmm.split(":"); return int(h) * 60 + int(m)

def check_availability(staff, start: datetime, end: datetime, services) -> None:
    """Raise 400 when the booking breaks opening hours, the stylist's shift, days off or skills."""
    if not staff.is_active:
        raise HTTPException(400, f"{staff.full_name} is not available")
    s, e = start.astimezone(TZ), end.astimezone(TZ)
    if s.date() != e.date() or _mins(s.strftime("%H:%M")) < OPEN_MIN or _mins(e.strftime("%H:%M")) > CLOSE_MIN:
        raise HTTPException(400, "Appointments must fall within opening hours (08:00 - 20:00)")
    days = staff.work_days if staff.work_days is not None else [1, 2, 3, 4, 5, 6]
    wd = (s.weekday() + 1) % 7  # Python Mon=0 -> our Sun=0
    if wd not in days:
        raise HTTPException(400, f"{staff.full_name} does not work on {DAYS[wd]}s")
    a, b = staff.shift_start or "08:00", staff.shift_end or "18:00"
    if _mins(s.strftime("%H:%M")) < _mins(a) or _mins(e.strftime("%H:%M")) > _mins(b):
        raise HTTPException(400, f"{staff.full_name} works {a} - {b} on that day")
    if staff.skills:
        miss = [x.name for x in services if x.id not in staff.skills]
        if miss:
            raise HTTPException(400, f"{staff.full_name} does not offer {miss[0]}")
