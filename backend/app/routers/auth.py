import time
from collections import defaultdict, deque
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import User
from ..security import verify_password, create_token, DUMMY_HASH
from ..deps import current_user, audit

router = APIRouter(prefix="/auth", tags=["auth"])
_FAILS = defaultdict(deque)  # per-process; use Redis if you scale to several instances

def _key(req: Request, email: str):
    ip = (req.headers.get("x-forwarded-for") or (req.client.host if req.client else "")).split(",")[0].strip()
    return f"{ip}|{email.lower()}"

def _check(k):
    q = _FAILS[k]; t = time.time()
    while q and t - q[0] > 900: q.popleft()
    if len(q) >= 5: raise HTTPException(429, "Too many failed attempts. Try again in 15 minutes.")

class Login(BaseModel):
    email: EmailStr
    password: str

@router.post("/login")
def login(d: Login, request: Request, db: Session = Depends(get_db)):
    k = _key(request, d.email); _check(k)
    u = db.scalar(select(User).where(User.email == d.email.lower()))
    good, upgraded = verify_password(d.password, u.password_hash if u else DUMMY_HASH)
    if not u or not u.is_active or not good:
        _FAILS[k].append(time.time())
        audit(db, None, "login_failed", "user", detail={"email": d.email}); db.commit()
        raise HTTPException(401, "Invalid credentials")
    _FAILS.pop(k, None)
    if upgraded: u.password_hash = upgraded   # transparent bcrypt -> Argon2id upgrade
    audit(db, u, "login", "user", u.id); db.commit()
    return {"access_token": create_token(u.id), "token_type": "bearer"}

@router.get("/me")
def me(u: User = Depends(current_user)):
    return {"id": u.id, "email": u.email, "name": u.full_name,
            "role": u.role.name, "permissions": u.role.permissions}
