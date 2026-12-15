# Launch checklist

## Railway variables
`DATABASE_URL` (reference the Postgres service), `SECRET_KEY` (`openssl rand -hex 32`; at least 32 characters, the app will not start with a weak one),
`ADMIN_EMAIL`, `ADMIN_PASSWORD`, `CORS_ORIGINS` (your app URL). Optional: `ACCESS_TOKEN_MINUTES` (default 600 = a working day),
`PUBLIC_BOOKINGS_PER_HOUR` (default 8 per visitor), `ENABLE_DOCS=true` (API docs, development only).

## First day
1. Sign in as the admin, open **My account** and change the password.
2. **Settings**: salon name, phone, receipt footer. **Services**, **Staff** (working days, shift, services each person offers), **Inventory** (products, alert levels).
3. **Users**: one account per person (receptionist, stylist, manager). Check what each role can see under **Roles**.
4. Make a real test sale and a test booking from `/book` on a phone.

## Backups
Turn on automatic backups for the Railway Postgres service (check your plan) and also take a weekly `pg_dump`. Test a restore once before you rely on it.

## Known limits
* A completed sale cannot be voided or refunded in the app (wallet refunds exist). Handle mistakes with the owner/manager and a note until this is added.
* M-Pesa and card are recorded manually (reference code); there is no live payment processing or automatic confirmation.
* Login and booking rate limits are kept in memory, which is correct for one running instance; use a shared store if you scale to several.
* Tokens last for `ACCESS_TOKEN_MINUTES`; changing a password does not end sessions that are already signed in.

## What was tested
Backend API suite (SQLite and PostgreSQL), migrations on PostgreSQL, simultaneous-request tests on PostgreSQL (wallet, stock, double-booking, duplicate clients),
103 real-browser checks, a clean install from `requirements.txt`, and dependency scans (no known vulnerabilities at the time).
Not tested: the Railway deployment itself, the Docker image build, real M-Pesa, receipt printers, heavy load.
