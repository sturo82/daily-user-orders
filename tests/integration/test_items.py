import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from decimal import Decimal

import pytest

from app.models.customer import Customer
from app.models.enums import DeliveryType, OrderStatus
from app.models.order import Order
from app.models.product import Product


@pytest.fixture
def order_with_product(test_db, client):
    customer = Customer(first_name="Test", last_name="User", email=f"items.test.{uuid.uuid4()}@example.com")
    test_db.add(customer)
    test_db.flush()

    product = Product(name="Kettlebell", price=Decimal("49.99"), stock=10)
    test_db.add(product)
    test_db.flush()

    order = Order(
        customer_id=customer.id,
        reference=f"ORD-{date.today().strftime('%Y%m%d')}-T{str(uuid.uuid4())[:3].upper()}",
        date=date.today(),
        status=OrderStatus.PENDING,
        delivery_type=DeliveryType.PICKUP,
    )
    test_db.add(order)
    test_db.flush()

    return {"order": order, "product": product, "customer": customer}


def test_add_item_success(client, order_with_product):
    order = order_with_product["order"]
    product = order_with_product["product"]

    resp = client.post(f"/orders/{order.id}/items", json={
        "product_id": str(product.id),
        "quantity": 3,
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["quantity"] == 3
    assert data["product_id"] == str(product.id)

    product_resp = client.get(f"/products/{product.id}")
    assert product_resp.json()["stock"] == 7


def test_add_item_insufficient_stock(client, order_with_product):
    order = order_with_product["order"]
    product = order_with_product["product"]

    resp = client.post(f"/orders/{order.id}/items", json={
        "product_id": str(product.id),
        "quantity": 999,
    })
    assert resp.status_code == 409

    product_resp = client.get(f"/products/{product.id}")
    assert product_resp.json()["stock"] == product.stock


def test_add_item_zero_quantity(client, order_with_product):
    order = order_with_product["order"]
    product = order_with_product["product"]

    resp = client.post(f"/orders/{order.id}/items", json={
        "product_id": str(product.id),
        "quantity": 0,
    })
    assert resp.status_code == 422


def test_add_item_negative_quantity(client, order_with_product):
    order = order_with_product["order"]
    product = order_with_product["product"]

    resp = client.post(f"/orders/{order.id}/items", json={
        "product_id": str(product.id),
        "quantity": -1,
    })
    assert resp.status_code == 422


def test_add_item_unknown_product(client, order_with_product):
    order = order_with_product["order"]

    resp = client.post(f"/orders/{order.id}/items", json={
        "product_id": str(uuid.uuid4()),
        "quantity": 1,
    })
    assert resp.status_code == 404


def test_add_item_unknown_order(client, order_with_product):
    product = order_with_product["product"]

    resp = client.post(f"/orders/{uuid.uuid4()}/items", json={
        "product_id": str(product.id),
        "quantity": 1,
    })
    assert resp.status_code == 404


def test_delete_item_restores_stock(client, order_with_product):
    order = order_with_product["order"]
    product = order_with_product["product"]
    initial_stock = product.stock

    add_resp = client.post(f"/orders/{order.id}/items", json={
        "product_id": str(product.id),
        "quantity": 4,
    })
    assert add_resp.status_code == 201
    item_id = add_resp.json()["id"]

    stock_after_add = client.get(f"/products/{product.id}").json()["stock"]
    assert stock_after_add == initial_stock - 4

    del_resp = client.delete(f"/orders/{order.id}/items/{item_id}")
    assert del_resp.status_code == 204

    stock_after_del = client.get(f"/products/{product.id}").json()["stock"]
    assert stock_after_del == initial_stock


def test_delete_item_not_found(client, order_with_product):
    order = order_with_product["order"]
    resp = client.delete(f"/orders/{order.id}/items/{uuid.uuid4()}")
    assert resp.status_code == 404


def test_delete_item_unknown_order(client):
    resp = client.delete(f"/orders/{uuid.uuid4()}/items/{uuid.uuid4()}")
    assert resp.status_code == 404


def test_delete_item_wrong_order(client, order_with_product, test_db):
    order = order_with_product["order"]
    product = order_with_product["product"]

    add_resp = client.post(f"/orders/{order.id}/items", json={
        "product_id": str(product.id),
        "quantity": 1,
    })
    item_id = add_resp.json()["id"]

    other_customer = Customer(first_name="Other", last_name="User", email=f"other.{uuid.uuid4()}@example.com")
    test_db.add(other_customer)
    test_db.flush()
    other_order = Order(
        customer_id=other_customer.id,
        reference=f"ORD-{date.today().strftime('%Y%m%d')}-X{str(uuid.uuid4())[:3].upper()}",
        date=date.today(),
        status=OrderStatus.PENDING,
        delivery_type=DeliveryType.PICKUP,
    )
    test_db.add(other_order)
    test_db.flush()

    resp = client.delete(f"/orders/{other_order.id}/items/{item_id}")
    assert resp.status_code == 404


def test_remove_item_after_product_deleted(client, order_with_product, test_db):
    order = order_with_product["order"]
    product = order_with_product["product"]

    add_resp = client.post(f"/orders/{order.id}/items", json={
        "product_id": str(product.id),
        "quantity": 2,
    })
    assert add_resp.status_code == 201
    item_id = add_resp.json()["id"]

    from unittest.mock import patch
    with patch("app.services.order_service.product_repo.get_by_id_for_update", return_value=None):
        resp = client.delete(f"/orders/{order.id}/items/{item_id}")
    assert resp.status_code == 204


def test_order_includes_items(client, order_with_product):
    order = order_with_product["order"]
    product = order_with_product["product"]

    client.post(f"/orders/{order.id}/items", json={
        "product_id": str(product.id),
        "quantity": 2,
    })

    resp = client.get(f"/orders/{order.id}")
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert len(items) >= 1
    assert any(i["product_id"] == str(product.id) for i in items)


def test_concurrent_stock_updates(db_engine):
    """
    N+1 concurrent requests on a product with stock N:
    exactly N should succeed (201) and at least 1 should fail (409).
    Final stock must be 0.
    """
    from sqlalchemy.orm import sessionmaker
    from fastapi.testclient import TestClient
    from app.database import get_db, Base
    from app.main import app

    Base.metadata.create_all(bind=db_engine)
    Session = sessionmaker(bind=db_engine)

    session = Session()
    try:
        stock_n = 5
        customer = Customer(
            first_name="Concurrent",
            last_name="Test",
            email=f"concurrent.{uuid.uuid4()}@example.com",
        )
        session.add(customer)
        session.flush()

        product = Product(name="Limited Item", price=Decimal("10.00"), stock=stock_n)
        session.add(product)
        session.flush()

        order = Order(
            customer_id=customer.id,
            reference=f"ORD-CONC-{str(uuid.uuid4())[:8].upper()}",
            date=date.today(),
            status=OrderStatus.PENDING,
            delivery_type=DeliveryType.PICKUP,
        )
        session.add(order)
        session.commit()

        product_id = product.id
        order_id = order.id
    finally:
        session.close()

    # Each thread gets its own real DB session (no rollback override) so that
    # SELECT FOR UPDATE locking actually works across concurrent connections.
    def make_request(_):
        def real_db():
            s = Session()
            try:
                yield s
            finally:
                s.close()

        app.dependency_overrides[get_db] = real_db
        with TestClient(app) as c:
            resp = c.post(f"/orders/{order_id}/items", json={
                "product_id": str(product_id),
                "quantity": 1,
            })
        return resp

    with ThreadPoolExecutor(max_workers=stock_n + 1) as executor:
        futures = [executor.submit(make_request, i) for i in range(stock_n + 1)]
        responses = [f.result() for f in as_completed(futures)]

    app.dependency_overrides.clear()

    statuses = [r.status_code for r in responses]
    successes = statuses.count(201)
    failures = statuses.count(409)

    assert successes == stock_n, f"Expected {stock_n} successes, got {successes}"
    assert failures >= 1, f"Expected at least 1 failure, got {failures}"

    session2 = Session()
    try:
        final_product = session2.query(Product).filter(Product.id == product_id).first()
        assert final_product.stock == 0, f"Expected stock=0, got {final_product.stock}"
    finally:
        session2.close()
