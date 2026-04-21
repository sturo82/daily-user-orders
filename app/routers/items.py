from uuid import UUID

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.order_item import OrderItemCreate, OrderItemRead
from app.services import order_service

router = APIRouter(prefix="/orders/{order_id}/items", tags=["items"])


@router.post("", response_model=OrderItemRead, status_code=201, summary="Aggiungi item all'ordine",
             description="Decrementa lo stock del prodotto. Ritorna 409 se lo stock è insufficiente, "
                         "404 se ordine o prodotto non esistono. Quantità deve essere > 0.")
def add_item(order_id: UUID, body: OrderItemCreate, db: Session = Depends(get_db)):
    return order_service.add_item(db, order_id, body.product_id, body.quantity)


@router.delete("/{item_id}", status_code=204, summary="Rimuovi item dall'ordine",
               description="Ripristina lo stock del prodotto con la quantità dell'item rimosso.")
def remove_item(order_id: UUID, item_id: UUID, db: Session = Depends(get_db)):
    order_service.remove_item(db, order_id, item_id)
    return Response(status_code=204)
