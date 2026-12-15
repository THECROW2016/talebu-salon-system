from pydantic import model_validator
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    ACCESS_TOKEN_MINUTES: int = 600          # a working day, so staff are not signed out mid-shift
    PUBLIC_BOOKINGS_PER_HOUR: int = 8        # per visitor address, for the public booking page
    ENABLE_DOCS: bool = False                # expose /docs (leave off in production)
    CORS_ORIGINS: str = "http://localhost:5173"
    CURRENCY: str = "KES"
    ADMIN_EMAIL: str = "admin@example.com"
    ADMIN_PASSWORD: str = ""

    @model_validator(mode="after")
    def _check_secret(self):
        if len(self.SECRET_KEY) < 32 or "change-me" in self.SECRET_KEY.lower():
            raise ValueError("SECRET_KEY must be a random value of at least 32 characters. Generate one with: openssl rand -hex 32")
        return self

    @property
    def db_url(self) -> str:  # Railway may supply postgres://
        u = self.DATABASE_URL
        return u.replace("postgres://", "postgresql://", 1) if u.startswith("postgres://") else u

settings = Settings()
