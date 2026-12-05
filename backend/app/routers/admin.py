from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import User, Role, AuditLog, SalonSetting
from ..deps import require, audit
from ..security import hash_password
from ..perms import ALL

router = APIRouter(tags=["admin"])

class UserIn(BaseModel):
    email: EmailStr; full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=10, max_length=128); role_id: int

class UserPatch(BaseModel):
    full_name: str | None = None; role_id: int | None = None
    is_active: bool | None = None; password: str | None = Field(default=None, min_length=10, max_length=128)

class RoleIn(BaseModel):
    name: str = Field(min_length=2, max_length=50); permissions: list[str]

def _out(u): return {"id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role.name, "is_active": u.is_active}

@router.get("/users")
def users(db: Session = Depends(get_db), me=Depends(require("users.manage"))):
    return [_out(u) for u in db.scalars(select(User).order_by(User.full_name))]

@router.post("/users", status_code=201)
def add_user(d: UserIn, db: Session = Depends(get_db), me=Depends(require("users.manage"))):
    if db.scalar(select(User).where(User.email == d.email.lower())): raise HTTPException(409, "Email already in use")
    if not db.get(Role, d.role_id): raise HTTPException(400, "Unknown role")
    u = User(email=d.email.lower(), full_name=d.full_name, role_id=d.role_id, password_hash=hash_password(d.password))
    db.add(u); db.flush(); audit(db, me, "create", "user", u.id); db.commit(); db.refresh(u); return _out(u)

@router.patch("/users/{uid}")
def patch_user(uid: int, d: UserPatch, db: Session = Depends(get_db), me=Depends(require("users.manage"))):
    u = db.get(User, uid)
    if not u: raise HTTPException(404)
    if uid == me.id and d.is_active is False: raise HTTPException(400, "You cannot deactivate yourself")
    data = d.model_dump(exclude_none=True)
    if "password" in data: u.password_hash = hash_password(data.pop("password"))
    for k, v in data.items(): setattr(u, k, v)
    audit(db, me, "update", "user", uid, {"fields": list(d.model_dump(exclude_none=True))}); db.commit(); db.refresh(u); return _out(u)

@router.get("/roles")
def roles(db: Session = Depends(get_db), me=Depends(require("users.manage"))):
    return {"roles": db.scalars(select(Role)).all(), "available_permissions": ALL}

@router.post("/roles", status_code=201)
def add_role(d: RoleIn, db: Session = Depends(get_db), me=Depends(require("users.manage"))):
    if bad := [p for p in d.permissions if p not in ALL]: raise HTTPException(400, f"Unknown permissions: {bad}")
    r = Role(name=d.name, permissions=d.permissions); db.add(r); db.flush(); audit(db, me, "create", "role", r.id); db.commit(); return r

@router.put("/roles/{rid}")
def edit_role(rid: int, d: RoleIn, db: Session = Depends(get_db), me=Depends(require("users.manage"))):
    r = db.get(Role, rid)
    if not r: raise HTTPException(404)
    if r.name == "Admin": raise HTTPException(400, "Admin role is fixed")
    if bad := [p for p in d.permissions if p not in ALL]: raise HTTPException(400, f"Unknown permissions: {bad}")
    r.name, r.permissions = d.name, d.permissions; audit(db, me, "update", "role", rid); db.commit(); return r

@router.get("/audit-logs")
def audit_logs(limit: int = 100, db: Session = Depends(get_db), me=Depends(require("audit.read"))):
    return db.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(min(limit, 500))).all()

ALLOWED = {"salon_name", "phone", "address", "receipt_footer", "currency"}
@router.get("/settings")
def get_settings(db: Session = Depends(get_db), me=Depends(require("services.read"))):
    return {s.key: s.value for s in db.scalars(select(SalonSetting))}

@router.put("/settings")
def put_settings(d: dict[str, str], db: Session = Depends(get_db), me=Depends(require("settings.write"))):
    if bad := set(d) - ALLOWED: raise HTTPException(400, f"Unknown settings: {sorted(bad)}")
    for k, v in d.items():
        row = db.get(SalonSetting, k)
        if row: row.value = v
        else: db.add(SalonSetting(key=k, value=v))
    audit(db, me, "update", "settings", detail=d); db.commit(); return d
