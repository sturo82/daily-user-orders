from datetime import date
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.exceptions import InvalidStatusTransitionException, NotFoundException
from app.models.enums import DeliveryType, OrderStatus
from app.models.order import Order
from app.repositories import item_repository as item_repo
from app.repositories import order_repository as order_repo
from app.repositories import product_repository as product_repo
from app.schemas.order import OrderCreate, OrderUpdate

ALLOWED_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.PENDING: {OrderStatus.CONFIRMED, OrderStatus.CANCELLED},
    OrderStatus.CONFIRMED: {OrderStatus.SHIPPED, OrderStatus.READY_FOR_PICKUP, OrderStatus.CANCELLED},
    OrderStatus.SHIPPED: {OrderStatus.DELIVERED},
    OrderStatus.READY_FOR_PICKUP: {OrderStatus.PICKED_UP},
    OrderStatus.DELIVERED: set(),
    OrderStatus.PICKED_UP: set(),
    OrderStatus.CANCELLED: set(),
}


def _generate_reference(db: Session, order_date: date) -> str:
    date_str = order_date.strftime("%Y%m%d")
    prefix = f"ORD-{date_str}-"
    max_ref = db.query(func.max(Order.reference)).filter(
        Order.reference.like(f"{prefix}%")
    ).scalar()
    next_num = 1 if max_ref is None else int(max_ref.split("-")[-1]) + 1
    return f"{prefix}{next_num:04d}"


def list_orders(
    db: Session,
    filter_date: date | None = None,
    customer_id: UUID | None = None,
    status: OrderStatus | None = None,
    search: str | None = None,
) -> list[Order]:
    if search:
        from app.services.search_service import search_service
        return search_service.search_orders(db, search, filter_date, customer_id, status)
    return order_repo.get_all(db, filter_date, customer_id, status)


def get_order(db: Session, id: UUID) -> Order:
    order = order_repo.get_by_id(db, id)
    if order is None:
        raise NotFoundException(f"Order {id} not found")
    return order


def create_order(db: Session, data: OrderCreate) -> Order:
    from app.repositories import customer_repository as customer_repo
    if customer_repo.get_by_id(db, data.customer_id) is None:
        raise NotFoundException(f"Customer {data.customer_id} not found")
    reference = _generate_reference(db, data.date)
    order = order_repo.create(db, data, reference)
    db.commit()
    db.refresh(order)
    _try_index(order)
    return order


def update_order(db: Session, id: UUID, data: OrderUpdate) -> Order:
    order = get_order(db, id)
    order = order_repo.update(db, order, data)
    db.commit()
    db.refresh(order)
    _try_index(order)
    return order


def update_order_status(db: Session, id: UUID, new_status: OrderStatus) -> Order:
    order = get_order(db, id)
    allowed = ALLOWED_TRANSITIONS[order.status]
    if new_status not in allowed:
        raise InvalidStatusTransitionException(
            f"Cannot transition from {order.status} to {new_status}"
        )
    # delivery_type-specific constraints for CONFIRMED
    if order.status == OrderStatus.CONFIRMED:
        if new_status == OrderStatus.SHIPPED and order.delivery_type != DeliveryType.SHIPPING:
            raise InvalidStatusTransitionException(
                "SHIPPED is only allowed when delivery_type is SHIPPING"
            )
        if new_status == OrderStatus.READY_FOR_PICKUP and order.delivery_type != DeliveryType.PICKUP:
            raise InvalidStatusTransitionException(
                "READY_FOR_PICKUP is only allowed when delivery_type is PICKUP"
            )
    order.status = new_status
    db.commit()
    db.refresh(order)
    return order


def delete_order(db: Session, id: UUID) -> None:
    order = get_order(db, id)
    order_id = order.id
    order_repo.delete(db, order)
    db.commit()
    _try_delete_index(order_id)


def add_item(db: Session, order_id: UUID, product_id: UUID, quantity: int) -> object:
    from app.exceptions import InsufficientStockException
    order = order_repo.get_by_id(db, order_id)
    if order is None:
        raise NotFoundException(f"Order {order_id} not found")
    product = product_repo.get_by_id_for_update(db, product_id)
    if product is None:
        raise NotFoundException(f"Product {product_id} not found")
    if product.stock < quantity:
        raise InsufficientStockException(
            f"Insufficient stock: requested {quantity}, available {product.stock}"
        )
    product.stock -= quantity
    item = item_repo.create(db, order_id, product_id, quantity)
    db.commit()
    db.refresh(item)
    db.refresh(order)
    _try_index(order)
    return item


def remove_item(db: Session, order_id: UUID, item_id: UUID) -> None:
    order = order_repo.get_by_id(db, order_id)
    if order is None:
        raise NotFoundException(f"Order {order_id} not found")
    item = item_repo.get_by_id(db, item_id)
    if item is None or item.order_id != order_id:
        raise NotFoundException(f"Item {item_id} not found in order {order_id}")
    product = product_repo.get_by_id_for_update(db, item.product_id)
    if product is not None:
        product.stock += item.quantity
    item_repo.delete(db, item)
    db.commit()


def _try_index(order: Order) -> None:  # pragma: no cover
    try:
        from app.services.search_service import search_service
        search_service.index_order(order)
    except Exception:
        pass


def _try_delete_index(order_id: UUID) -> None:  # pragma: no cover
    try:
        from app.services.search_service import search_service
        search_service.delete_order(order_id)
    except Exception:
        pass
