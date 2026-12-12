import base64, binascii, re
from pydantic import model_validator
from pydantic_settings import BaseSettings

HOWTO = ("Generate with:  SECRET_KEY=$(openssl rand -hex 64)  PEPPER=$(openssl rand -hex 32)  "
         "DATA_KEYS=k1:$(openssl rand -base64 32)  PII_INDEX_KEY=$(openssl rand -base64 32)")

def _key32(name: str, v: str) -> bytes:
    try: raw = base64.b64decode(v.strip(), validate=True)
    except (binascii.Error, ValueError): raise ValueError(f"{name} must be base64. {HOWTO}")
    if len(raw) != 32: raise ValueError(f"{name} must decode to exactly 32 bytes (256 bits). {HOWTO}")
    return raw

class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str                      # signs login tokens (HMAC-SHA512)
    SECRET_KEY_PREVIOUS: str = ""        # comma-separated old keys still accepted while rotating
    PEPPER: str                          # secret mixed into every password before Argon2id
    DATA_KEYS: str                       # "k1:<base64 32 bytes>[,k0:<old>]": first key encrypts, all keys decrypt
    PII_INDEX_KEY: str                   # base64 32 bytes: HMAC key for searchable phone indexes
    ENABLE_DOCS: bool = False            # expose /docs (leave off in production)
    ACCESS_TOKEN_MINUTES: int = 60
    CORS_ORIGINS: str = "http://localhost:5173"
    CURRENCY: str = "KES"
    ADMIN_EMAIL: str = "admin@example.com"
    ADMIN_PASSWORD: str = ""

    @model_validator(mode="after")
    def _check_secrets(self):
        for name, minimum in (("SECRET_KEY", 64), ("PEPPER", 32)):
            v = getattr(self, name)
            if len(v) < minimum or "change-me" in v.lower():
                raise ValueError(f"{name} must be a random value of at least {minimum} characters. {HOWTO}")
        if self.SECRET_KEY == self.PEPPER: raise ValueError("SECRET_KEY and PEPPER must be different values")
        _key32("PII_INDEX_KEY", self.PII_INDEX_KEY); self.data_keys  # validates DATA_KEYS
        return self

    @property
    def db_url(self) -> str:
        u = self.DATABASE_URL
        return u.replace("postgres://", "postgresql://", 1) if u.startswith("postgres://") else u

    @property
    def jwt_keys(self) -> list[str]:
        return [self.SECRET_KEY] + [k.strip() for k in self.SECRET_KEY_PREVIOUS.split(",") if k.strip()]

    @property
    def data_keys(self) -> dict[str, bytes]:
        out = {}
        for item in self.DATA_KEYS.split(","):
            kid, _, b64 = item.strip().partition(":")
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,16}", kid) or not b64: raise ValueError(f"DATA_KEYS entries look like k1:<base64>. {HOWTO}")
            if kid in out: raise ValueError(f"DATA_KEYS has a duplicate key id '{kid}'")
            out[kid] = _key32("DATA_KEYS", b64)
        if not out: raise ValueError(f"DATA_KEYS is empty. {HOWTO}")
        return out

    @property
    def active_kid(self) -> str:
        return self.DATA_KEYS.split(",")[0].strip().partition(":")[0]

    @property
    def index_key(self) -> bytes:
        return _key32("PII_INDEX_KEY", self.PII_INDEX_KEY)

settings = Settings()
