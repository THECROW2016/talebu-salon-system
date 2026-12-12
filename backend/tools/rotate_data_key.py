"""Re-encrypt every protected column with the *active* data key so an old key can be retired.

1. Add a new key at the FRONT of DATA_KEYS (keep the old one):   DATA_KEYS="k2:<new>,k1:<old>"   and redeploy
2. Run:  python tools/rotate_data_key.py
3. When it reports 0 values left on old keys, remove the old key from DATA_KEYS and redeploy.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select, inspect
from sqlalchemy.orm.attributes import flag_modified
from app.db import SessionLocal
from app.crypto import EncryptedText
from app.config import settings
from app import models

def main() -> None:
    db, rewritten, stale = SessionLocal(), 0, 0
    for cls in (models.Client, models.Staff):
        cols = [c.key for c in inspect(cls).columns if isinstance(c.type, EncryptedText)]
        for row in db.scalars(select(cls)):
            for col in cols:
                if getattr(row, col) is not None:   # reading decrypts (fails loudly if a key is missing); flagging forces a re-encrypt
                    flag_modified(row, col); rewritten += 1
    db.commit()
    raw = db.connection().connection
    for table, cols in (("clients", ("phone", "email", "notes")), ("staff", ("phone", "email"))):
        for col in cols:
            cur = raw.cursor(); cur.execute(f"SELECT COUNT(*) FROM {table} WHERE {col} IS NOT NULL AND {col} NOT LIKE %s" if "postgres" in settings.db_url else f"SELECT COUNT(*) FROM {table} WHERE {col} IS NOT NULL AND {col} NOT LIKE ?", (f"v1:{settings.active_kid}:%",))
            stale += cur.fetchone()[0]
    print(f"re-encrypted {rewritten} values with key '{settings.active_kid}'; {stale} value(s) still on another key")

if __name__ == "__main__":
    main()
