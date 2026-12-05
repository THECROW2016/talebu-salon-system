"""Run once after migrations: python seed.py"""
from sqlalchemy import select
from app.db import SessionLocal
from app.models import Role, User
from app.security import hash_password
from app.config import settings

from app.perms import ROLES
db = SessionLocal()
for n, p in ROLES.items():
    r = db.scalar(select(Role).where(Role.name == n))
    if r: r.permissions = p
    else: db.add(Role(name=n, permissions=p))
db.flush()
if not settings.ADMIN_PASSWORD: raise SystemExit("Set ADMIN_PASSWORD")
if not db.scalar(select(User).where(User.email == settings.ADMIN_EMAIL)):
    admin = db.scalar(select(Role).where(Role.name == "Admin"))
    db.add(User(email=settings.ADMIN_EMAIL, full_name="Administrator", role_id=admin.id,
                password_hash=hash_password(settings.ADMIN_PASSWORD)))
db.commit(); print("Seeded")
