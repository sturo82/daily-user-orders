from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.enums import OrderStatus
from app.schemas.order import OrderCreate, OrderRead, OrderStatusUpdate, OrderUpdate
from app.services import order_service

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("", response_model=list[OrderRead], summary="Lista ordini",
            description="Filtri opzionali: date, customer_id, status, search. "
                        "La ricerca usa Elasticsearch se disponibile, altrimenti ILIKE su Postgres.")
def list_orders(
    filter_date: date | None = Query(default=None, alias="date"),
    customer_id: UUID | None = None,
    status: OrderStatus | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
):
    return order_service.list_orders(db, filter_date, customer_id, status, search)


@router.post("", response_model=OrderRead, status_code=201, summary="Crea ordine",
             description="Genera automaticamente un reference ORD-YYYYMMDD-NNNN. "
                         "Se delivery_type è SHIPPING, shipping_address è obbligatorio. "
                         "Il customer_id deve esistere, altrimenti 404.")
def create_order(body: OrderCreate, db: Session = Depends(get_db)):
    return order_service.create_order(db, body)


@router.get("/{id}", response_model=OrderRead, summary="Dettaglio ordine",
            description="Include customer e items con i relativi prodotti.")
def get_order(id: UUID, db: Session = Depends(get_db)):
    return order_service.get_order(db, id)


@router.put("/{id}", response_model=OrderRead, summary="Aggiorna ordine",
            description="Aggiorna i campi dell'ordine (non lo stato). Tutti i campi sono opzionali.")
def update_order(id: UUID, body: OrderUpdate, db: Session = Depends(get_db)):
    return order_service.update_order(db, id, body)


@router.patch("/{id}/status", response_model=OrderRead, summary="Transizione di stato",
              description="Transizioni valide: PENDING→CONFIRMED/CANCELLED, "
                          "CONFIRMED→SHIPPED (solo SHIPPING)/READY_FOR_PICKUP (solo PICKUP)/CANCELLED, "
                          "SHIPPED→DELIVERED, READY_FOR_PICKUP→PICKED_UP. "
                          "Ritorna 422 per transizioni non valide.")
def update_order_status(id: UUID, body: OrderStatusUpdate, db: Session = Depends(get_db)):
    return order_service.update_order_status(db, id, body.status)


@router.delete("/{id}", status_code=204, summary="Elimina ordine",
               description="Elimina l'ordine e tutti i suoi items (cascade).")
def delete_order(id: UUID, db: Session = Depends(get_db)):
    order_service.delete_order(db, id)
    return Response(status_code=204)
