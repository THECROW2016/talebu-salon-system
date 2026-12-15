# End-to-end browser tests
Drive the real app in headless Chromium (Playwright) against a throw-away database. Two suites:
* `run.py` (62 checks): sign-in, Appointments planner, Staff, Reports, Expenses, phone layout.
* `business_day.py` (41 checks): catalogue, stock, clients and wallets, the till with split payments and receipts, commissions, reports, users and permissions,
  password change, roles, audit log, settings, and the public booking page on a phone.

    pip install playwright httpx && playwright install chromium
    cd frontend && npm ci && npm run build && cd ../backend
    export DATABASE_URL=sqlite:////tmp/e2e.db SECRET_KEY=$(openssl rand -hex 32) ADMIN_EMAIL=admin@example.com ADMIN_PASSWORD='Adm1nPassw0rd!' PUBLIC_BOOKINGS_PER_HOUR=1000
    rm -f /tmp/e2e.db && python -c "from app.db import Base, engine; import app.models; Base.metadata.create_all(engine)" && python seed.py
    uvicorn app.main:app --port 8000 &
    python ../tests/e2e/seed.py && mkdir -p shots && python ../tests/e2e/run.py        # then recreate the database and run business_day.py

Both suites were also run against PostgreSQL (use a `postgresql://` DATABASE_URL and `alembic upgrade head` instead of `create_all`).
