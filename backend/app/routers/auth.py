import time
from collections import defaultdict, deque
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import User
from ..security import verify_password, create_token, hash_password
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
    if not u or not u.is_active or not verify_password(d.password, u.password_hash):
        _FAILS[k].append(time.time())
        audit(db, None, "login_failed", "user", detail={"email": d.email}); db.commit()
        raise HTTPException(401, "Invalid credentials")
    _FAILS.pop(k, None)
    audit(db, u, "login", "user", u.id); db.commit()
    return {"access_token": create_token(u.id), "token_type": "bearer"}

@router.get("/me")
def me(u: User = Depends(current_user)):
    return {"id": u.id, "email": u.email, "name": u.full_name,
            "role": u.role.name, "permissions": u.role.permissions}


class ChangePassword(BaseModel):
    current_password: str
    new_password: str = Field(min_length=10, max_length=128)

@router.post("/change-password")
def change_password(d: ChangePassword, u: User = Depends(current_user), db: Session = Depends(get_db)):
    k = f"pw|{u.id}"; _check(k)   # same lock-out as sign-in, so a stolen session cannot guess the current password
    if not verify_password(d.current_password, u.password_hash):
        _FAILS[k].append(time.time()); audit(db, u, "password_change_failed", "user", u.id); db.commit()
        raise HTTPException(400, "Current password is incorrect")
    if d.new_password == d.current_password: raise HTTPException(400, "Choose a password different from the current one")
    u.password_hash = hash_password(d.new_password); _FAILS.pop(k, None)
    audit(db, u, "password_changed", "user", u.id); db.commit()
    return {"ok": True}
