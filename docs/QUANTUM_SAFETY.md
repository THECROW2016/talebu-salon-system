# Quantum-safety guide

## The threat, in plain terms
A large quantum computer would break **public-key** cryptography (RSA, elliptic curves) using Shor's algorithm. It does **not** break
**symmetric** cryptography and hashing (AES, HMAC, SHA-2/3); Grover's algorithm only halves their effective strength, so 256-bit keys keep ~128-bit security.

The practical risk today is **"harvest now, decrypt later"**: someone records encrypted traffic or steals a database backup now, and reads it years later.
NIST finalised the post-quantum standards in 2024 (ML-KEM FIPS 203, ML-DSA FIPS 204, SLH-DSA FIPS 205) and tells organisations to start migrating now.

## What this system uses, and its status
| Asset | Mechanism | Quantum status |
|---|---|---|
| Login tokens | HMAC-SHA-512, key >= 512 bits, rotation supported | Safe (symmetric) |
| Passwords | Argon2id over an HMAC-SHA-512 pepper; legacy bcrypt upgraded at next login | Safe (hash), and much harder to brute-force |
| Client phone / email / notes, staff phone / email | AES-256-GCM per value, key id in each value, bound to its column | Safe; a stolen database or backup is unreadable without `DATA_KEYS` |
| Phone lookup | HMAC-SHA-256 "blind index" (full number, last 4 digits) | Safe |
| Browser <-> server (TLS) | Terminated by the hosting platform | **Not in this code. Check it, see below** |
| Database connection, disk, backups | Platform | Ask your host / verify |

No RSA, ECDSA, ECDH or Diffie-Hellman is used anywhere in the application code. All crypto lives in `backend/app/crypto.py` and `security.py`,
so an algorithm can be replaced in one place.

## The part code cannot fix: TLS (harvest-now-decrypt-later)
The browser's key exchange is negotiated with whatever terminates HTTPS in front of the app (on Railway, Railway's edge). Browsers already offer the
hybrid post-quantum group **X25519MLKEM768**; whether the connection uses it depends on that edge.

Test your own deployment (needs OpenSSL 3.5+):

    tools/check_pq_tls.sh your-app.up.railway.app

* **ACTIVE**: nothing more to do.
* **Only classical**: personal data in transit is protected only against today's computers. Options, best first:
  1. Ask your host for hybrid ML-KEM support (Railway has an open feature request for custom domains; their API host already negotiates it, but that is not proof for your domain, so test).
  2. Put Cloudflare in front of the domain: it offers hybrid ML-KEM to visitors by default. The leg from Cloudflare to Railway is post-quantum only if the origin supports it.
  3. Run a Cloudflare Tunnel (`cloudflared`) as a second Railway service pointing at the app, so the origin leg is also post-quantum.
* The most sensitive data is additionally AES-256-GCM encrypted *inside* the database, so a database leak does not depend on TLS.

## Setup (required: the app refuses to start without these)
    SECRET_KEY=$(openssl rand -hex 64)          # >= 64 characters
    PEPPER=$(openssl rand -hex 32)              # different from SECRET_KEY
    DATA_KEYS=k1:$(openssl rand -base64 32)     # 32 random bytes
    PII_INDEX_KEY=$(openssl rand -base64 32)    # 32 random bytes
Store them in Railway variables (and a password manager). **If `DATA_KEYS` is lost, the encrypted personal data cannot be recovered.** Back them up separately from the database.

### Upgrading an existing database
Set the four variables, deploy, and the start-up migration (`alembic upgrade head`) encrypts existing clients and staff in place and prints a warning if two
clients share one number. Existing passwords keep working and are upgraded to Argon2id when each person next signs in. Take a database backup first.

## Rotation
* **Login key**: put the new value in `SECRET_KEY`, the old one in `SECRET_KEY_PREVIOUS`; remove the old one after `ACCESS_TOKEN_MINUTES`.
* **Data key**: `DATA_KEYS="k2:<new>,k1:<old>"`, deploy, run `python backend/tools/rotate_data_key.py`, then remove `k1`.
* **Pepper**: cannot be rotated in place (it is part of every password hash); users would need a password reset.
* **`PII_INDEX_KEY`**: changing it breaks phone search until every client is re-indexed; do not rotate without a re-index migration.

## What is *not* protected (deliberately)
Client and staff **names**, appointment times, sale amounts, expenses and wallet balances are plain columns, because the app searches, sorts and totals them.
Anyone who can read the live database and the app's environment can read everything; keep Railway access and variables tightly controlled.
Phone search is exact (full number in any format, or last 4 digits), not partial.

## Verified by tests
`backend/smoke_test.py`: values are ciphertext in the database; tampering, wrong-column and unknown-key reads fail closed; bcrypt -> Argon2id upgrade; forged,
`alg=none`, expired and wrong-issuer tokens rejected; weak/placeholder/duplicate secrets stop the app starting; headers and docs lock-down.
Migration tested on legacy plaintext data (upgrade, read-back, re-run, downgrade). `tests/e2e`: 62 browser checks under the strict security headers.
