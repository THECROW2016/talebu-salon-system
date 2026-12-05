# Talehu Beauty Parlour – Salon Management System (single salon, KES)

A full-stack salon operations app: React/Vite frontend, FastAPI backend, and PostgreSQL database. The admin app includes bookings, clients, POS, staff, services, stock, expenses, reporting, users and roles. The customer-facing booking page is available at `/book` and creates appointments in the same database used by the staff calendar.

## Run locally

1. Start PostgreSQL and create a database named `salon`.
2. In `backend`, create a virtual environment, install dependencies, and configure the environment:

   ```sh
   cd backend
   python -m venv .venv
   . .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env
   # Set DATABASE_URL, SECRET_KEY, ADMIN_EMAIL and ADMIN_PASSWORD in .env
   alembic upgrade head
   python seed.py
   uvicorn app.main:app --reload
   ```

3. In a separate terminal, run the web app:

   ```sh
   cd frontend
   npm install
   npm run dev
   ```

   Open `http://localhost:5173` for the staff sign-in and `http://localhost:5173/book` for customer bookings. The Vite dev server proxies API requests to FastAPI on port 8000. API documentation is at `http://localhost:8000/docs`.

## Database

SQLAlchemy models and the initial Alembic migration define the salon data schema. PostgreSQL is used in deployment; SQLite can be used for local smoke tests. Apply schema changes with `alembic upgrade head`.

## Deploy

This app includes a Python API and a database, so GitHub Pages alone cannot host the full system. Deploy the repository as a Docker/Railway service with a PostgreSQL service, or use another host that supports Python containers and PostgreSQL.

1. Create a Railway project from this repository and add PostgreSQL.
2. Set `DATABASE_URL` to the PostgreSQL service reference, `SECRET_KEY` to a generated secret (`openssl rand -hex 32`), `ADMIN_EMAIL`, `ADMIN_PASSWORD`, and `CORS_ORIGINS` to the deployed URL.
3. Deploy. The root Dockerfile builds the frontend, applies migrations and starts FastAPI, which serves both the API and built UI.
4. Change the initial admin password after first sign-in.

## Public booking API

- `GET /api/public/catalog` returns active services and staff for the booking page.
- `POST /api/public/bookings` validates the requested services, active stylist, future date, and schedule conflicts before saving the client and appointment.

Money is represented in KES. Reports use Africa/Nairobi day boundaries.

## Interactive demo
`preview/index.html` is a single-file clickable demo (sample data, resets on refresh; demo logins admin/admin123, manager/manager123, reception/reception123, stylist/stylist123). Open it in a browser. It is not the production app and its logins are not secure.
