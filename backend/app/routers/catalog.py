from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import Service, Product, Supplier, StockMovement
from ..deps import require, audit

router = APIRouter(tags=["catalog"])
M = dict(ge=0, max_digits=12, decimal_places=2)

class ServiceIn(BaseModel):
    name: str = Field(min_length=2, max_length=120); price: Decimal = Field(**M)
    duration_min: int = Field(gt=0, le=720); is_active: bool = True

class ProductIn(BaseModel):
    name: str = Field(min_length=2, max_length=120); sku: str | None = None
    price: Decimal = Field(**M); cost: Decimal = Field(default=Decimal(0), **M)
    low_stock_threshold: int = Field(default=5, ge=0)

class SupplierIn(BaseModel):
    name: str = Field(min_length=2, max_length=120); phone: str | None = None

class PurchaseIn(BaseModel):
    product_id: int; qty: int = Field(gt=0, le=100000); unit_cost: Decimal = Field(**M)
    supplier_id: int | None = None; reference: str | None = None

class AdjustIn(BaseModel):
    product_id: int; qty_change: int; note: str = Field(min_length=3)

def _save(db, u, model, data, obj=None, entity=""):
    obj = obj or model(); [setattr(obj, k, v) for k, v in data.model_dump().items()]
    db.add(obj); db.flush(); audit(db, u, "save", entity, obj.id); db.commit(); return obj

@router.get("/services")
def services(db: Session = Depends(get_db), u=Depends(require("services.read"))):
    return db.scalars(select(Service).order_by(Service.name)).all()
@router.post("/services", status_code=201)
def add_service(d: ServiceIn, db: Session = Depends(get_db), u=Depends(require("services.write"))):
    return _save(db, u, Service, d, entity="service")
@router.put("/services/{i}")
def edit_service(i: int, d: ServiceIn, db: Session = Depends(get_db), u=Depends(require("services.write"))):
    o = db.get(Service, i)
    if not o: raise HTTPException(404)
    return _save(db, u, Service, d, o, "service")

@router.get("/products")
def products(db: Session = Depends(get_db), u=Depends(require("inventory.read"))):
    return db.scalars(select(Product).order_by(Product.name)).all()
@router.post("/products", status_code=201)
def add_product(d: ProductIn, db: Session = Depends(get_db), u=Depends(require("inventory.write"))):
    return _save(db, u, Product, d, entity="product")
@router.put("/products/{i}")
def edit_product(i: int, d: ProductIn, db: Session = Depends(get_db), u=Depends(require("inventory.write"))):
    o = db.get(Product, i)
    if not o: raise HTTPException(404)
    return _save(db, u, Product, d, o, "product")

@router.get("/suppliers")
def suppliers(db: Session = Depends(get_db), u=Depends(require("inventory.read"))):
    return db.scalars(select(Supplier).order_by(Supplier.name)).all()
@router.post("/suppliers", status_code=201)
def add_supplier(d: SupplierIn, db: Session = Depends(get_db), u=Depends(require("inventory.write"))):
    return _save(db, u, Supplier, d, entity="supplier")

@router.post("/inventory/purchase", status_code=201)
def purchase(d: PurchaseIn, db: Session = Depends(get_db), u=Depends(require("inventory.write"))):
    p = db.scalar(select(Product).where(Product.id == d.product_id).with_for_update())
    if not p: raise HTTPException(404, "Product not found")
    p.stock += d.qty; p.cost = d.unit_cost
    db.add(StockMovement(product_id=p.id, qty_change=d.qty, reason="purchase", reference=d.reference, supplier_id=d.supplier_id))
    audit(db, u, "purchase", "product", p.id, {"qty": d.qty, "unit_cost": str(d.unit_cost)}); db.commit(); return p

@router.post("/inventory/adjust")
def adjust(d: AdjustIn, db: Session = Depends(get_db), u=Depends(require("inventory.write"))):
    p = db.scalar(select(Product).where(Product.id == d.product_id).with_for_update())
    if not p: raise HTTPException(404)
    if p.stock + d.qty_change < 0: raise HTTPException(400, "Stock cannot go negative")
    p.stock += d.qty_change
    db.add(StockMovement(product_id=p.id, qty_change=d.qty_change, reason="adjustment", reference=d.note))
    audit(db, u, "adjust", "product", p.id, {"change": d.qty_change, "note": d.note}); db.commit(); return p

@router.get("/inventory/low-stock")
def low_stock(db: Session = Depends(get_db), u=Depends(require("inventory.read"))):
    return db.scalars(select(Product).where(Product.stock <= Product.low_stock_threshold).order_by(Product.stock)).all()

@router.get("/inventory/movements")
def movements(product_id: int | None = None, db: Session = Depends(get_db), u=Depends(require("inventory.read"))):
    q = select(StockMovement).order_by(StockMovement.id.desc()).limit(200)
    if product_id: q = q.where(StockMovement.product_id == product_id)
    return db.scalars(q).all()
