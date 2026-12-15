from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from .config import settings
from .routers import auth, clients, appointments, pos, staff, catalog, finance, admin, public

app = FastAPI(title="Salon Management System", docs_url="/docs" if settings.ENABLE_DOCS else None, redoc_url=None, openapi_url="/openapi.json" if settings.ENABLE_DOCS else None)
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.CORS_ORIGINS.split(",")],
                   allow_credentials=True, allow_methods=["GET", "POST", "PUT", "DELETE"],
                   allow_headers=["Authorization", "Content-Type"])
CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; "
       "font-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")

@app.middleware("http")
async def security_headers(request, call_next):
    resp = await call_next(request); h = resp.headers
    h["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    h["X-Content-Type-Options"] = "nosniff"; h["X-Frame-Options"] = "DENY"; h["Referrer-Policy"] = "same-origin"
    h["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if not (settings.ENABLE_DOCS and request.url.path in ("/docs", "/openapi.json")): h["Content-Security-Policy"] = CSP
    if request.url.path.startswith("/api"): h["Cache-Control"] = "no-store"
    return resp

for r in (auth, clients, appointments, pos, staff, catalog, finance, admin, public):
    app.include_router(r.router, prefix="/api")

@app.get("/health/ready")
def ready():
    """Used by the host's health check: only 'ready' when the database answers."""
    from sqlalchemy import text
    from .db import engine
    try:
        with engine.connect() as c: c.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(503, "database unavailable")
    return {"status": "ready"}

@app.get("/health")
def health(): return {"status": "ok", "currency": settings.CURRENCY}

DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"): raise HTTPException(404)
        f = (DIST / path).resolve()
        return FileResponse(f if path and f.is_file() and DIST in f.parents else DIST / "index.html")
