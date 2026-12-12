import base64, hashlib, hmac
from datetime import datetime, timedelta, timezone
import bcrypt, jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from .config import settings

# ---- passwords: Argon2id (memory-hard, OWASP profile) over an HMAC-SHA-512 "pepper" pre-hash.
# The pepper lives in the environment, not the database, so a stolen database alone cannot be brute-forced offline.
_ph = PasswordHasher(time_cost=3, memory_cost=19456, parallelism=1)

def _pre(password: str) -> str:
    return base64.b64encode(hmac.new(settings.PEPPER.encode(), password.encode(), hashlib.sha512).digest()).decode()

def hash_password(password: str) -> str:
    return _ph.hash(_pre(password))

DUMMY_HASH = hash_password("timing-equaliser-not-a-real-password")   # verified for unknown users so login time does not reveal them

def verify_password(password: str, stored: str) -> tuple[bool, str | None]:
    """Returns (is_valid, upgraded_hash). Old bcrypt hashes still work and are upgraded to Argon2id on the next successful login."""
    if stored.startswith("$argon2"):
        try:
            _ph.verify(stored, _pre(password))
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return False, None
        return True, (hash_password(password) if _ph.check_needs_rehash(stored) else None)
    if stored.startswith("$2"):
        try: good = bcrypt.checkpw(password.encode()[:72], stored.encode())
        except ValueError: return False, None
        return good, (hash_password(password) if good else None)
    return False, None

# ---- login tokens: HMAC-SHA-512 with a >=512-bit key (symmetric, so not affected by Shor's algorithm). Old keys can still verify during rotation.
ALG, ISS = "HS512", "talehu-salon"

def create_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_MINUTES), "iss": ISS}, settings.jwt_keys[0], algorithm=ALG)

def decode_token(token: str) -> int:
    for key in settings.jwt_keys:
        try:
            return int(jwt.decode(token, key, algorithms=[ALG], issuer=ISS, options={"require": ["exp", "sub", "iss"]})["sub"])
        except jwt.InvalidSignatureError:
            continue
    raise jwt.InvalidTokenError("bad signature")
