from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import (ForeignKey, String, Numeric, DateTime, Integer, Boolean, Text,
                        JSON, Table, Column, CheckConstraint, event)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator
from .db import Base
from .crypto import EncryptedText

def now(): return datetime.now(timezone.utc)

class UTCDateTime(TypeDecorator):
    """Timezone-aware timestamps stored as UTC everywhere (PostgreSQL timestamptz; SQLite drops tz info, so normalise)."""
    impl = DateTime(timezone=True)
    cache_ok = True
    def process_bind_param(self, value, dialect):
        if value is None: return None
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
    def process_result_value(self, value, dialect):
        return value if value is None or value.tzinfo else value.replace(tzinfo=timezone.utc)
Money = Numeric(12, 2)
PK = dict(primary_key=True)

class Role(Base):
    __tablename__ = "roles"
    id: Mapped[int] = mapped_column(**PK)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    permissions: Mapped[list] = mapped_column(JSON, default=list)  # e.g. ["pos.sell","pos.discount"]

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(**PK)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    role: Mapped[Role] = relationship(lazy="joined")

class Client(Base):
    __tablename__ = "clients"
    id: Mapped[int] = mapped_column(**PK)
    full_name: Mapped[str] = mapped_column(String(120), index=True)
    # personal data is AES-256-GCM encrypted at rest; phone is found through keyed blind indexes
    phone: Mapped[str] = mapped_column(EncryptedText("clients.phone"))
    phone_idx: Mapped[str | None] = mapped_column(String(64), unique=True, index=True)
    phone_tail: Mapped[str | None] = mapped_column(String(64), index=True)
    email: Mapped[str | None] = mapped_column(EncryptedText("clients.email"))
    notes: Mapped[str | None] = mapped_column(EncryptedText("clients.notes"))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now)
    wallet: Mapped["Wallet"] = relationship(back_populates="client", uselist=False)

class Wallet(Base):
    __tablename__ = "wallets"
    __table_args__ = (CheckConstraint("balance >= 0", name="wallet_non_negative"),)
    id: Mapped[int] = mapped_column(**PK)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), unique=True)
    balance: Mapped[Decimal] = mapped_column(Money, default=0)
    client: Mapped[Client] = relationship(back_populates="wallet")

class WalletTxn(Base):  # immutable ledger
    __tablename__ = "wallet_transactions"
    id: Mapped[int] = mapped_column(**PK)
    wallet_id: Mapped[int] = mapped_column(ForeignKey("wallets.id"), index=True)
    kind: Mapped[str] = mapped_column(String(10))  # deposit|deduct|refund
    amount: Mapped[Decimal] = mapped_column(Money)
    balance_after: Mapped[Decimal] = mapped_column(Money)
    reference: Mapped[str | None] = mapped_column(String(60))
    note: Mapped[str | None] = mapped_column(String(255))
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now)

@event.listens_for(WalletTxn, "before_update")
@event.listens_for(WalletTxn, "before_delete")
def _ledger_immutable(*_):
    raise ValueError("Wallet ledger entries are immutable")

class Staff(Base):
    __tablename__ = "staff"
    id: Mapped[int] = mapped_column(**PK)
    full_name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str | None] = mapped_column(EncryptedText("staff.phone"))
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    commission_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0)  # percent
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    title: Mapped[str | None] = mapped_column(String(60), default="Stylist")
    email: Mapped[str | None] = mapped_column(EncryptedText("staff.email"))
    work_days: Mapped[list | None] = mapped_column(JSON, default=lambda: [1, 2, 3, 4, 5, 6])  # 0=Sun..6=Sat
    shift_start: Mapped[str | None] = mapped_column(String(5), default="08:00")
    shift_end: Mapped[str | None] = mapped_column(String(5), default="18:00")
    skills: Mapped[list | None] = mapped_column(JSON, default=list)  # service ids; empty = offers every service

class Attendance(Base):
    __tablename__ = "attendance"
    id: Mapped[int] = mapped_column(**PK)
    staff_id: Mapped[int] = mapped_column(ForeignKey("staff.id"), index=True)
    clock_in: Mapped[datetime] = mapped_column(UTCDateTime(), default=now)
    clock_out: Mapped[datetime | None] = mapped_column(UTCDateTime())

class Service(Base):
    __tablename__ = "services"
    id: Mapped[int] = mapped_column(**PK)
    name: Mapped[str] = mapped_column(String(120))
    price: Mapped[Decimal] = mapped_column(Money)
    duration_min: Mapped[int] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

appt_services = Table("appointment_services", Base.metadata,
    Column("appointment_id", ForeignKey("appointments.id"), primary_key=True),
    Column("service_id", ForeignKey("services.id"), primary_key=True))

class Appointment(Base):
    __tablename__ = "appointments"
    id: Mapped[int] = mapped_column(**PK)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id"), index=True)
    staff_id: Mapped[int] = mapped_column(ForeignKey("staff.id"), index=True)
    start_at: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)
    end_at: Mapped[datetime] = mapped_column(UTCDateTime())
    status: Mapped[str] = mapped_column(String(15), default="booked")  # booked|completed|cancelled|no_show
    services: Mapped[list[Service]] = relationship(secondary=appt_services)

class Supplier(Base):
    __tablename__ = "suppliers"
    id: Mapped[int] = mapped_column(**PK)
    name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str | None] = mapped_column(String(20))

class Product(Base):
    __tablename__ = "products"
    __table_args__ = (CheckConstraint("stock >= 0", name="stock_non_negative"),)
    id: Mapped[int] = mapped_column(**PK)
    name: Mapped[str] = mapped_column(String(120))
    sku: Mapped[str | None] = mapped_column(String(40), unique=True)
    price: Mapped[Decimal] = mapped_column(Money)
    cost: Mapped[Decimal] = mapped_column(Money, default=0)
    stock: Mapped[int] = mapped_column(Integer, default=0)
    low_stock_threshold: Mapped[int] = mapped_column(Integer, default=5)

class StockMovement(Base):
    __tablename__ = "stock_movements"
    id: Mapped[int] = mapped_column(**PK)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    qty_change: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str] = mapped_column(String(20))  # purchase|sale|adjustment
    reference: Mapped[str | None] = mapped_column(String(60))
    supplier_id: Mapped[int | None] = mapped_column(ForeignKey("suppliers.id"))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now)

class Sale(Base):
    __tablename__ = "sales"
    id: Mapped[int] = mapped_column(**PK)
    receipt_no: Mapped[str] = mapped_column(String(30), unique=True)
    client_id: Mapped[int | None] = mapped_column(ForeignKey("clients.id"))
    cashier_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    subtotal: Mapped[Decimal] = mapped_column(Money)
    discount: Mapped[Decimal] = mapped_column(Money, default=0)
    total: Mapped[Decimal] = mapped_column(Money)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now, index=True)
    items: Mapped[list["SaleItem"]] = relationship(cascade="all")
    payments: Mapped[list["Payment"]] = relationship(cascade="all")

class SaleItem(Base):
    __tablename__ = "sale_items"
    id: Mapped[int] = mapped_column(**PK)
    sale_id: Mapped[int] = mapped_column(ForeignKey("sales.id"), index=True)
    service_id: Mapped[int | None] = mapped_column(ForeignKey("services.id"))
    product_id: Mapped[int | None] = mapped_column(ForeignKey("products.id"))
    staff_id: Mapped[int | None] = mapped_column(ForeignKey("staff.id"))
    description: Mapped[str] = mapped_column(String(120))
    qty: Mapped[int] = mapped_column(Integer, default=1)
    unit_price: Mapped[Decimal] = mapped_column(Money)

class Payment(Base):
    __tablename__ = "payments"
    id: Mapped[int] = mapped_column(**PK)
    sale_id: Mapped[int] = mapped_column(ForeignKey("sales.id"), index=True)
    method: Mapped[str] = mapped_column(String(10))  # cash|mpesa|card|wallet
    amount: Mapped[Decimal] = mapped_column(Money)
    reference: Mapped[str | None] = mapped_column(String(60))  # e.g. M-Pesa code

class Commission(Base):
    __tablename__ = "commissions"
    id: Mapped[int] = mapped_column(**PK)
    staff_id: Mapped[int] = mapped_column(ForeignKey("staff.id"), index=True)
    sale_id: Mapped[int] = mapped_column(ForeignKey("sales.id"))
    amount: Mapped[Decimal] = mapped_column(Money)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now)

class Expense(Base):
    __tablename__ = "expenses"
    id: Mapped[int] = mapped_column(**PK)
    category: Mapped[str] = mapped_column(String(60))
    amount: Mapped[Decimal] = mapped_column(Money)
    description: Mapped[str | None] = mapped_column(String(255))
    method: Mapped[str | None] = mapped_column(String(10), default="Cash")
    incurred_on: Mapped[datetime] = mapped_column(UTCDateTime(), default=now)

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(**PK)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(60))
    entity: Mapped[str] = mapped_column(String(40))
    entity_id: Mapped[str | None] = mapped_column(String(40))
    detail: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=now, index=True)

class SalonSetting(Base):
    __tablename__ = "salon_settings"
    key: Mapped[str] = mapped_column(String(60), primary_key=True)
    value: Mapped[str] = mapped_column(Text)
