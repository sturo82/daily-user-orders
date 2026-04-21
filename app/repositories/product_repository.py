from uuid import UUID

from sqlalchemy.orm import Session

from app.models.product import Product
from app.schemas.product import ProductCreate, ProductUpdate


def get_all(db: Session) -> list[Product]:
    return db.query(Product).all()


def get_by_id(db: Session, id: UUID) -> Product | None:
    return db.query(Product).filter(Product.id == id).first()


def get_by_id_for_update(db: Session, id: UUID) -> Product | None:
    return db.query(Product).filter(Product.id == id).with_for_update().first()


def create(db: Session, data: ProductCreate) -> Product:
    product = Product(**data.model_dump())
    db.add(product)
    db.flush()
    db.refresh(product)
    return product


def update(db: Session, product: Product, data: ProductUpdate) -> Product:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(product, field, value)
    db.flush()
    db.refresh(product)
    return product


def delete(db: Session, product: Product) -> None:
    db.delete(product)
    db.flush()
