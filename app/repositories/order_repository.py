from datetime import date
from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.models.enums import OrderStatus
from app.models.order import Order
from app.schemas.order import OrderCreate, OrderUpdate


def get_all(
    db: Session,
    filter_date: date | None = None,
    customer_id: UUID | None = None,
    status: OrderStatus | None = None,
    search: str | None = None,
) -> list[Order]:
    q = db.query(Order).options(
        joinedload(Order.customer),
        joinedload(Order.items),
    )
    if filter_date is not None:
        q = q.filter(Order.date == filter_date)
    if customer_id is not None:
        q = q.filter(Order.customer_id == customer_id)
    if status is not None:
        q = q.filter(Order.status == status)
    if search is not None:
        pattern = f"%{search}%"
        q = q.filter(Order.reference.ilike(pattern) | Order.notes.ilike(pattern))
    return q.all()


def get_by_id(db: Session, id: UUID) -> Order | None:
    return (
        db.query(Order)
        .options(joinedload(Order.customer), joinedload(Order.items))
        .filter(Order.id == id)
        .first()
    )


def create(db: Session, data: OrderCreate, reference: str) -> Order:
    order = Order(
        customer_id=data.customer_id,
        reference=reference,
        date=data.date,
        delivery_type=data.delivery_type,
        shipping_address=data.shipping_address,
        shipping_cost=data.shipping_cost,
        notes=data.notes,
    )
    db.add(order)
    db.flush()
    db.refresh(order)
    return order


def update(db: Session, order: Order, data: OrderUpdate) -> Order:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(order, field, value)
    db.flush()
    db.refresh(order)
    return order


def delete(db: Session, order: Order) -> None:
    db.delete(order)
    db.flush()
