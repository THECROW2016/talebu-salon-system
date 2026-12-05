import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from .db import get_db
from .models import User, AuditLog
from .security import decode_token

bearer = HTTPBearer()

def current_user(cred=Depends(bearer), db: Session = Depends(get_db)) -> User:
    try:
        uid = decode_token(cred.credentials)
    except (jwt.PyJWTError, ValueError):
        raise HTTPException(401, "Invalid or expired token")
    u = db.get(User, uid)
    if not u or not u.is_active:
        raise HTTPException(401, "Inactive user")
    return u

def has_perm(user: User, perm: str) -> bool:
    p = user.role.permissions
    return "*" in p or perm in p

def require(perm: str):
    def dep(user: User = Depends(current_user)) -> User:
        if not has_perm(user, perm):
            raise HTTPException(403, f"Missing permission: {perm}")
        return user
    return dep

def audit(db: Session, user, action: str, entity: str, entity_id=None, detail=None):
    db.add(AuditLog(user_id=user.id if user else None, action=action, entity=entity,
                    entity_id=str(entity_id) if entity_id is not None else None, detail=detail))
