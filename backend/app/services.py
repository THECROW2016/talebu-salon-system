from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from .models import Wallet, WalletTxn, Client

def get_or_create_wallet(db: Session, client_id: int) -> Wallet:
    w = db.scalar(select(Wallet).where(Wallet.client_id == client_id))
    if not w:
        if not db.get(Client, client_id):
            raise HTTPException(404, "Client not found")
        w = Wallet(client_id=client_id, balance=Decimal(0)); db.add(w); db.flush()
    return w

def post_wallet(db: Session, client_id: int, kind: str, amount: Decimal, user_id: int,
                reference: str | None = None, note: str | None = None) -> WalletTxn:
    """Only way to change a balance: row-locks wallet, updates balance and writes ledger entry
    in the caller's transaction (caller commits, so both succeed or both roll back)."""
    if amount <= 0:
        raise HTTPException(400, "Amount must be positive")
    get_or_create_wallet(db, client_id)
    w = db.scalar(select(Wallet).where(Wallet.client_id == client_id).with_for_update())
    delta = amount if kind in ("deposit", "refund") else -amount
    if w.balance + delta < 0:
        raise HTTPException(400, "Insufficient wallet balance")
    w.balance += delta
    t = WalletTxn(wallet_id=w.id, kind=kind, amount=amount, balance_after=w.balance,
                  reference=reference, note=note, user_id=user_id)
    db.add(t); db.flush()
    return t
