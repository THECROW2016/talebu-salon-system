# Talehu Beauty Parlour – Salon Management System (single salon, KES)
FastAPI + PostgreSQL + React (Vite, Tailwind). One Railway service serves both API (`/api`, docs at `/docs`) and the built UI.

## Run locally
    cd backend && python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
    cp .env.example .env            # set DATABASE_URL (Postgres), SECRET_KEY, ADMIN_PASSWORD
    alembic upgrade head && python seed.py && uvicorn app.main:app --reload
    cd ../frontend && npm install && npm run dev      # http://localhost:5173 (proxies /api to :8000)
Sign in with ADMIN_EMAIL / ADMIN_PASSWORD, then create staff users under Users.

## Deploy on Railway
1. Push this repo to GitHub; in Railway create a project from the repo (the root `Dockerfile` is used) and add a PostgreSQL service.
2. Variables: `DATABASE_URL` (reference the Postgres service), `SECRET_KEY` (`openssl rand -hex 32`), `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `CORS_ORIGINS` (your Railway URL).
3. Deploy. On start it runs migrations, seeds roles/admin, and starts the server. Change the admin password after first login.

## Notes
- Money is `Numeric(12,2)`; reports use Africa/Nairobi day boundaries.
- Login is limited to 5 failures per IP+email per 15 minutes (in-memory; use Redis if you run several instances).
- Stock purchases reduce profit through cost of goods when sold, so do not also log them as expenses.
- `backend/smoke_test.py` runs an end-to-end API check on SQLite.
- Branding: `frontend/public/logo.png`.
