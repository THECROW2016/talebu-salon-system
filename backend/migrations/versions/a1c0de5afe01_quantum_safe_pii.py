"""Encrypt personal data at rest (AES-256-GCM) and add keyed phone indexes

Needs DATA_KEYS and PII_INDEX_KEY in the environment (same values the app will use). Safe to re-run: values already
starting with "v1:" are left alone. Password hashes are upgraded from bcrypt to Argon2id lazily, at each user's next login.
"""
from alembic import op
import sqlalchemy as sa

revision = "a1c0de5afe01"
down_revision = "05f5ce11afd6"
branch_labels = None
depends_on = None

def upgrade() -> None:
    from app.crypto import encrypt, is_encrypted, phone_indexes, blind_index, norm_phone
    with op.batch_alter_table("clients") as b:
        b.add_column(sa.Column("phone_idx", sa.String(64), nullable=True))
        b.add_column(sa.Column("phone_tail", sa.String(64), nullable=True))
        b.drop_index("ix_clients_phone")
        b.alter_column("phone", existing_type=sa.String(20), type_=sa.Text(), existing_nullable=False)
        b.alter_column("email", existing_type=sa.String(255), type_=sa.Text(), existing_nullable=True)
    with op.batch_alter_table("staff") as b:
        b.alter_column("phone", existing_type=sa.String(20), type_=sa.Text(), existing_nullable=True)
        b.alter_column("email", existing_type=sa.String(255), type_=sa.Text(), existing_nullable=True)
    conn, seen, dups = op.get_bind(), set(), 0
    for r in conn.execute(sa.text("SELECT id, phone, email, notes FROM clients")).mappings().all():
        if is_encrypted(r["phone"] or ""): continue
        idx, tail = phone_indexes(r["phone"])
        if idx in seen:   # two old rows were the same number written differently; keep both, make the 2nd index unique
            idx, dups = blind_index("client.phone.dup", f"{norm_phone(r['phone'])}#{r['id']}"), dups + 1
        seen.add(idx)
        conn.execute(sa.text("UPDATE clients SET phone=:p, email=:e, notes=:n, phone_idx=:i, phone_tail=:t WHERE id=:id"),
                     {"p": encrypt(r["phone"], "clients.phone"), "e": encrypt(r["email"], "clients.email") if r["email"] is not None else None,
                      "n": encrypt(r["notes"], "clients.notes") if r["notes"] is not None else None, "i": idx, "t": tail, "id": r["id"]})
    if dups: print(f"WARNING: {dups} client(s) shared a phone number with another client; review for duplicates")
    for r in conn.execute(sa.text("SELECT id, phone, email FROM staff")).mappings().all():
        conn.execute(sa.text("UPDATE staff SET phone=:p, email=:e WHERE id=:id"),
                     {"p": encrypt(r["phone"], "staff.phone") if r["phone"] and not is_encrypted(r["phone"]) else r["phone"],
                      "e": encrypt(r["email"], "staff.email") if r["email"] and not is_encrypted(r["email"]) else r["email"], "id": r["id"]})
    op.create_index("ix_clients_phone_idx", "clients", ["phone_idx"], unique=True)
    op.create_index("ix_clients_phone_tail", "clients", ["phone_tail"])

def downgrade() -> None:
    from app.crypto import decrypt
    conn = op.get_bind()
    for r in conn.execute(sa.text("SELECT id, phone, email, notes FROM clients")).mappings().all():
        conn.execute(sa.text("UPDATE clients SET phone=:p, email=:e, notes=:n WHERE id=:id"),
                     {"p": decrypt(r["phone"], "clients.phone"), "e": decrypt(r["email"], "clients.email") if r["email"] is not None else None,
                      "n": decrypt(r["notes"], "clients.notes") if r["notes"] is not None else None, "id": r["id"]})
    for r in conn.execute(sa.text("SELECT id, phone, email FROM staff")).mappings().all():
        conn.execute(sa.text("UPDATE staff SET phone=:p, email=:e WHERE id=:id"),
                     {"p": decrypt(r["phone"], "staff.phone") if r["phone"] else r["phone"], "e": decrypt(r["email"], "staff.email") if r["email"] else r["email"], "id": r["id"]})
    op.drop_index("ix_clients_phone_tail", table_name="clients"); op.drop_index("ix_clients_phone_idx", table_name="clients")
    with op.batch_alter_table("clients") as b:
        b.drop_column("phone_tail"); b.drop_column("phone_idx")
        b.alter_column("phone", existing_type=sa.Text(), type_=sa.String(20), existing_nullable=False)
        b.alter_column("email", existing_type=sa.Text(), type_=sa.String(255), existing_nullable=True)
        b.create_index("ix_clients_phone", ["phone"], unique=True)
    with op.batch_alter_table("staff") as b:
        b.alter_column("phone", existing_type=sa.Text(), type_=sa.String(20), existing_nullable=True)
        b.alter_column("email", existing_type=sa.Text(), type_=sa.String(255), existing_nullable=True)
