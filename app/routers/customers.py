from uuid import UUID

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.customer import CustomerCreate, CustomerRead, CustomerUpdate
from app.services import customer_service

router = APIRouter(prefix="/customers", tags=["customers"])


@router.get("", response_model=list[CustomerRead], summary="Lista clienti")
def list_customers(db: Session = Depends(get_db)):
    return customer_service.list_customers(db)


@router.post("", response_model=CustomerRead, status_code=201, summary="Crea cliente",
             description="Email deve essere unica. Ritorna 409 se già in uso.")
def create_customer(body: CustomerCreate, db: Session = Depends(get_db)):
    return customer_service.create_customer(db, body)


@router.get("/{id}", response_model=CustomerRead, summary="Dettaglio cliente")
def get_customer(id: UUID, db: Session = Depends(get_db)):
    return customer_service.get_customer(db, id)


@router.put("/{id}", response_model=CustomerRead, summary="Aggiorna cliente",
            description="Tutti i campi sono opzionali. Se cambi email, deve essere unica.")
def update_customer(id: UUID, body: CustomerUpdate, db: Session = Depends(get_db)):
    return customer_service.update_customer(db, id, body)


@router.delete("/{id}", status_code=204, summary="Elimina cliente")
def delete_customer(id: UUID, db: Session = Depends(get_db)):
    customer_service.delete_customer(db, id)
    return Response(status_code=204)
