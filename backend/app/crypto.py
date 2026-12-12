"""All encryption lives here so algorithms can be swapped in one place (crypto-agility).

Everything used is quantum-resistant: AES-256-GCM and HMAC-SHA-256 are symmetric/hash primitives. Shor's algorithm breaks
RSA/ECC but not these; Grover's algorithm only halves their strength, which leaves 256-bit keys at ~128-bit security.
"""
import base64, hashlib, hmac, os, re
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import Text
from sqlalchemy.types import TypeDecorator
from .config import settings

VERSION = "v1"                      # ciphertext format: v1:<key id>:<base64(nonce || ciphertext+tag)>
_KEYS = settings.data_keys
_ACTIVE = settings.active_kid
_INDEX_KEY = settings.index_key

class DecryptionError(Exception):
    pass

def encrypt(text: str, aad: str) -> str:
    nonce = os.urandom(12)          # 96-bit random nonce, unique per value
    ct = AESGCM(_KEYS[_ACTIVE]).encrypt(nonce, text.encode(), aad.encode())
    return f"{VERSION}:{_ACTIVE}:{base64.b64encode(nonce + ct).decode()}"

def is_encrypted(value: str) -> bool:
    return value.startswith(VERSION + ":") and value.count(":") == 2

def decrypt(token: str, aad: str) -> str:
    if not is_encrypted(token): return token          # legacy plaintext written before encryption was enabled
    _, kid, b64 = token.split(":")
    if kid not in _KEYS: raise DecryptionError(f"No data key '{kid}' configured (was it removed from DATA_KEYS?)")
    try:
        raw = base64.b64decode(b64, validate=True)
        return AESGCM(_KEYS[kid]).decrypt(raw[:12], raw[12:], aad.encode()).decode()
    except (InvalidTag, ValueError) as e:
        raise DecryptionError("Stored value failed its integrity check (tampered, or wrong column/key)") from e

class EncryptedText(TypeDecorator):
    """Column that is AES-256-GCM encrypted in the database and plain text in Python. `aad` binds each value to its column."""
    impl = Text
    cache_ok = True
    def __init__(self, aad: str):
        super().__init__(); self.aad = aad
    def process_bind_param(self, value, dialect):
        return None if value is None else encrypt(str(value), self.aad)
    def process_result_value(self, value, dialect):
        return None if value is None else decrypt(value, self.aad)

def blind_index(purpose: str, value: str) -> str:
    """Deterministic keyed hash so encrypted fields can still be looked up by exact value without storing them in plaintext."""
    return hmac.new(_INDEX_KEY, f"{purpose}\x00{value}".encode(), hashlib.sha256).hexdigest()

def norm_phone(p: str) -> str:
    """Canonical Kenyan form so 0712345678, +254712345678 and 254 712 345 678 are the same person."""
    d = re.sub(r"\D", "", p or "")
    if d.startswith("0") and len(d) == 10: return "254" + d[1:]
    if len(d) == 9: return "254" + d
    return d

def phone_indexes(p: str) -> tuple[str, str]:
    n = norm_phone(p)
    return blind_index("client.phone", n), blind_index("client.phone.tail", n[-4:])
