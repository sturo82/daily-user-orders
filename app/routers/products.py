from uuid import UUID

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.product import ProductCreate, ProductRead, ProductUpdate
from app.services import product_service

router = APIRouter(prefix="/products", tags=["products"])


@router.get("", response_model=list[ProductRead], summary="Lista prodotti")
def list_products(db: Session = Depends(get_db)):
    return product_service.list_products(db)


@router.post("", response_model=ProductRead, status_code=201, summary="Crea prodotto",
             description="Prezzo e stock devono essere >= 0.")
def create_product(body: ProductCreate, db: Session = Depends(get_db)):
    return product_service.create_product(db, body)


@router.get("/{id}", response_model=ProductRead, summary="Dettaglio prodotto")
def get_product(id: UUID, db: Session = Depends(get_db)):
    return product_service.get_product(db, id)


@router.put("/{id}", response_model=ProductRead, summary="Aggiorna prodotto",
            description="Tutti i campi sono opzionali.")
def update_product(id: UUID, body: ProductUpdate, db: Session = Depends(get_db)):
    return product_service.update_product(db, id, body)


@router.delete("/{id}", status_code=204, summary="Elimina prodotto")
def delete_product(id: UUID, db: Session = Depends(get_db)):
    product_service.delete_product(db, id)
    return Response(status_code=204)
