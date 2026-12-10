# End-to-end browser test
Drives the real app in headless Chromium (Playwright) against a throw-away SQLite database. 62 checks: sign-in, the Appointments planner,
Staff, Reports, Expenses, and the phone layout. Screenshots are written to `./shots/`.

    pip install playwright httpx && playwright install chromium
    cd frontend && npm ci && npm run build && cd ../backend
    export DATABASE_URL=sqlite:////tmp/e2e.db SECRET_KEY=$(openssl rand -hex 32) ADMIN_EMAIL=admin@example.com ADMIN_PASSWORD='Adm1nPassw0rd!'
    rm -f /tmp/e2e.db && python -c "from app.db import Base, engine; import app.models; Base.metadata.create_all(engine)" && python seed.py
    uvicorn app.main:app --port 8000 &
    python ../tests/e2e/seed.py && mkdir -p shots && python ../tests/e2e/run.py
