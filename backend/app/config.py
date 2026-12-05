from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    ACCESS_TOKEN_MINUTES: int = 60
    CORS_ORIGINS: str = "http://localhost:5173"
    CURRENCY: str = "KES"
    ADMIN_EMAIL: str = "admin@example.com"
    ADMIN_PASSWORD: str = ""

    @property
    def db_url(self) -> str:  # Railway may supply postgres://
        u = self.DATABASE_URL
        return u.replace("postgres://", "postgresql://", 1) if u.startswith("postgres://") else u

settings = Settings()
