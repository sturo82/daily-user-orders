from uuid import UUID

from sqlalchemy.orm import Session

from app.models.order_item import OrderItem


def create(db: Session, order_id: UUID, product_id: UUID, quantity: int) -> OrderItem:
    item = OrderItem(order_id=order_id, product_id=product_id, quantity=quantity)
    db.add(item)
    db.flush()
    db.refresh(item)
    return item


def get_by_id(db: Session, item_id: UUID) -> OrderItem | None:
    return db.query(OrderItem).filter(OrderItem.id == item_id).first()


def delete(db: Session, item: OrderItem) -> None:
    db.delete(item)
    db.flush()
