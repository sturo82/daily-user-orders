from uuid import UUID

from sqlalchemy.orm import Session

from app.exceptions import NotFoundException
from app.models.product import Product
from app.repositories import product_repository as repo
from app.schemas.product import ProductCreate, ProductUpdate


def list_products(db: Session) -> list[Product]:
    return repo.get_all(db)


def get_product(db: Session, id: UUID) -> Product:
    product = repo.get_by_id(db, id)
    if product is None:
        raise NotFoundException(f"Product {id} not found")
    return product


def create_product(db: Session, data: ProductCreate) -> Product:
    product = repo.create(db, data)
    db.commit()
    db.refresh(product)
    return product


def update_product(db: Session, id: UUID, data: ProductUpdate) -> Product:
    product = get_product(db, id)
    product = repo.update(db, product, data)
    db.commit()
    db.refresh(product)
    return product


def delete_product(db: Session, id: UUID) -> None:
    product = get_product(db, id)
    repo.delete(db, product)
    db.commit()
