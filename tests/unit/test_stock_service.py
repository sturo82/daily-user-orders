import uuid
from unittest.mock import MagicMock, patch

import pytest

from app.exceptions import InsufficientStockException, NotFoundException
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product


def _make_product(stock: int) -> Product:
    p = Product()
    p.id = uuid.uuid4()
    p.name = "Test Product"
    p.price = 10
    p.stock = stock
    return p


def _make_order() -> Order:
    o = Order()
    o.id = uuid.uuid4()
    return o


def _make_item(order_id, product_id, quantity) -> OrderItem:
    item = OrderItem()
    item.id = uuid.uuid4()
    item.order_id = order_id
    item.product_id = product_id
    item.quantity = quantity
    return item


@pytest.fixture
def db():
    return MagicMock()



class TestAddItem:
    def test_sufficient_stock_decrements(self, db):
        product = _make_product(stock=10)
        order = _make_order()
        item = _make_item(order.id, product.id, 3)

        with (
            patch("app.services.order_service.order_repo.get_by_id", return_value=order),
            patch("app.services.order_service.product_repo.get_by_id_for_update", return_value=product),
            patch("app.services.order_service.item_repo.create", return_value=item),
            patch("app.services.order_service._try_index"),
        ):
            from app.services import order_service
            result = order_service.add_item(db, order.id, product.id, 3)

        assert product.stock == 7
        assert result is item

    def test_insufficient_stock_raises(self, db):
        product = _make_product(stock=2)
        order = _make_order()

        with (
            patch("app.services.order_service.order_repo.get_by_id", return_value=order),
            patch("app.services.order_service.product_repo.get_by_id_for_update", return_value=product),
        ):
            from app.services import order_service
            with pytest.raises(InsufficientStockException):
                order_service.add_item(db, order.id, product.id, 5)

        assert product.stock == 2  # unchanged

    def test_zero_stock_raises(self, db):
        product = _make_product(stock=0)
        order = _make_order()

        with (
            patch("app.services.order_service.order_repo.get_by_id", return_value=order),
            patch("app.services.order_service.product_repo.get_by_id_for_update", return_value=product),
        ):
            from app.services import order_service
            with pytest.raises(InsufficientStockException):
                order_service.add_item(db, order.id, product.id, 1)

    def test_exact_stock_succeeds(self, db):
        product = _make_product(stock=5)
        order = _make_order()
        item = _make_item(order.id, product.id, 5)

        with (
            patch("app.services.order_service.order_repo.get_by_id", return_value=order),
            patch("app.services.order_service.product_repo.get_by_id_for_update", return_value=product),
            patch("app.services.order_service.item_repo.create", return_value=item),
            patch("app.services.order_service._try_index"),
        ):
            from app.services import order_service
            order_service.add_item(db, order.id, product.id, 5)

        assert product.stock == 0

    def test_order_not_found_raises(self, db):
        with patch("app.services.order_service.order_repo.get_by_id", return_value=None):
            from app.services import order_service
            with pytest.raises(NotFoundException):
                order_service.add_item(db, uuid.uuid4(), uuid.uuid4(), 1)

    def test_product_not_found_raises(self, db):
        order = _make_order()
        with (
            patch("app.services.order_service.order_repo.get_by_id", return_value=order),
            patch("app.services.order_service.product_repo.get_by_id_for_update", return_value=None),
        ):
            from app.services import order_service
            with pytest.raises(NotFoundException):
                order_service.add_item(db, order.id, uuid.uuid4(), 1)


class TestRemoveItem:
    def test_remove_restores_stock(self, db):
        order = _make_order()
        product = _make_product(stock=7)
        item = _make_item(order.id, product.id, 3)

        with (
            patch("app.services.order_service.order_repo.get_by_id", return_value=order),
            patch("app.services.order_service.item_repo.get_by_id", return_value=item),
            patch("app.services.order_service.product_repo.get_by_id_for_update", return_value=product),
            patch("app.services.order_service.item_repo.delete"),
        ):
            from app.services import order_service
            order_service.remove_item(db, order.id, item.id)

        assert product.stock == 10
