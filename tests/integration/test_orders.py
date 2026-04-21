import re
import uuid
from datetime import date
from unittest.mock import patch


ORDER_DATE = date.today().isoformat()
REFERENCE_RE = re.compile(r"^ORD-\d{8}-\d{4}$")


def _order_payload(customer_id, **kwargs):
    payload = {
        "customer_id": str(customer_id),
        "date": ORDER_DATE,
        "delivery_type": "PICKUP",
    }
    payload.update(kwargs)
    return payload


def test_create_order_success(client, sample_customer):
    resp = client.post("/orders", json=_order_payload(sample_customer.id))
    assert resp.status_code == 201
    data = resp.json()
    assert REFERENCE_RE.match(data["reference"])
    assert data["status"] == "PENDING"
    assert data["customer_id"] == str(sample_customer.id)


def test_create_order_shipping_requires_address(client, sample_customer):
    resp = client.post("/orders", json=_order_payload(
        sample_customer.id,
        delivery_type="SHIPPING",
    ))
    assert resp.status_code == 422


def test_create_order_shipping_with_address(client, sample_customer):
    resp = client.post("/orders", json=_order_payload(
        sample_customer.id,
        delivery_type="SHIPPING",
        shipping_address="Via Roma 1, Milano",
    ))
    assert resp.status_code == 201
    assert resp.json()["shipping_address"] == "Via Roma 1, Milano"


def test_create_order_unknown_customer(client):
    resp = client.post("/orders", json=_order_payload(uuid.uuid4()))
    assert resp.status_code == 404


def test_create_order_missing_fields(client):
    resp = client.post("/orders", json={"date": ORDER_DATE})
    assert resp.status_code == 422


def test_list_orders_empty(client):
    resp = client.get("/orders")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_list_orders_non_empty(client, sample_order):
    resp = client.get("/orders")
    assert resp.status_code == 200
    ids = [o["id"] for o in resp.json()]
    assert str(sample_order.id) in ids


def test_filter_by_date(client, sample_customer):
    today = date.today().isoformat()
    other_date = "2020-01-01"

    r1 = client.post("/orders", json=_order_payload(sample_customer.id, date=today))
    assert r1.status_code == 201

    resp = client.get(f"/orders?date={today}")
    assert resp.status_code == 200
    for o in resp.json():
        assert o["date"] == today

    resp2 = client.get(f"/orders?date={other_date}")
    assert resp2.status_code == 200
    for o in resp2.json():
        assert o["date"] == other_date


def test_filter_by_customer_id(client, sample_customer, test_db):
    from app.models.customer import Customer
    other = Customer(first_name="X", last_name="Y", email="filter.cust@example.com")
    test_db.add(other)
    test_db.flush()

    client.post("/orders", json=_order_payload(sample_customer.id))
    client.post("/orders", json=_order_payload(other.id))

    resp = client.get(f"/orders?customer_id={sample_customer.id}")
    assert resp.status_code == 200
    for o in resp.json():
        assert o["customer_id"] == str(sample_customer.id)


def test_filter_by_status(client, sample_customer):
    client.post("/orders", json=_order_payload(sample_customer.id))

    resp = client.get("/orders?status=PENDING")
    assert resp.status_code == 200
    for o in resp.json():
        assert o["status"] == "PENDING"


def test_search_by_notes(client, sample_customer):
    client.post("/orders", json=_order_payload(
        sample_customer.id,
        notes="fragile package handle with care",
    ))

    with patch("app.services.search_service.search_service.is_available", return_value=False):
        resp = client.get("/orders?search=fragile")
    assert resp.status_code == 200
    assert any("fragile" in (o.get("notes") or "") for o in resp.json())


def test_search_case_insensitive(client, sample_customer):
    client.post("/orders", json=_order_payload(
        sample_customer.id,
        notes="URGENT delivery",
    ))

    with patch("app.services.search_service.search_service.is_available", return_value=False):
        resp = client.get("/orders?search=urgent")
    assert resp.status_code == 200
    assert any("URGENT" in (o.get("notes") or "") for o in resp.json())


def test_get_order_includes_customer_and_items(client, sample_customer):
    r = client.post("/orders", json=_order_payload(sample_customer.id))
    order_id = r.json()["id"]

    resp = client.get(f"/orders/{order_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert "customer" in data
    assert data["customer"]["id"] == str(sample_customer.id)
    assert "items" in data


def test_get_order_not_found(client):
    resp = client.get(f"/orders/{uuid.uuid4()}")
    assert resp.status_code == 404


def test_update_order(client, sample_customer):
    r = client.post("/orders", json=_order_payload(sample_customer.id, notes="original"))
    order_id = r.json()["id"]
    original_ref = r.json()["reference"]

    resp = client.put(f"/orders/{order_id}", json={"notes": "updated"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["notes"] == "updated"
    assert data["reference"] == original_ref
    assert data["status"] == "PENDING"


def test_update_order_not_found(client):
    resp = client.put(f"/orders/{uuid.uuid4()}", json={"notes": "x"})
    assert resp.status_code == 404


def test_patch_status_valid_transition(client, sample_customer):
    r = client.post("/orders", json=_order_payload(sample_customer.id))
    order_id = r.json()["id"]

    resp = client.patch(f"/orders/{order_id}/status", json={"status": "CONFIRMED"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "CONFIRMED"


def test_patch_status_invalid_transition(client, sample_customer):
    r = client.post("/orders", json=_order_payload(sample_customer.id))
    order_id = r.json()["id"]

    resp = client.patch(f"/orders/{order_id}/status", json={"status": "DELIVERED"})
    assert resp.status_code == 422


def test_patch_status_not_found(client):
    resp = client.patch(f"/orders/{uuid.uuid4()}/status", json={"status": "CONFIRMED"})
    assert resp.status_code == 404


def test_delete_order(client, sample_customer):
    r = client.post("/orders", json=_order_payload(sample_customer.id))
    order_id = r.json()["id"]

    resp = client.delete(f"/orders/{order_id}")
    assert resp.status_code == 204

    resp2 = client.get(f"/orders/{order_id}")
    assert resp2.status_code == 404


def test_delete_order_not_found(client):
    resp = client.delete(f"/orders/{uuid.uuid4()}")
    assert resp.status_code == 404


def test_reference_sequential_same_date(client, sample_customer):
    today = date.today().isoformat()
    r1 = client.post("/orders", json=_order_payload(sample_customer.id, date=today))
    r2 = client.post("/orders", json=_order_payload(sample_customer.id, date=today))
    assert r1.status_code == 201
    assert r2.status_code == 201

    ref1 = r1.json()["reference"]
    ref2 = r2.json()["reference"]
    assert REFERENCE_RE.match(ref1)
    assert REFERENCE_RE.match(ref2)

    n1 = int(ref1.split("-")[-1])
    n2 = int(ref2.split("-")[-1])
    assert n2 == n1 + 1


def test_reference_resets_for_new_date(client, sample_customer):
    r = client.post("/orders", json=_order_payload(sample_customer.id, date="2025-06-01"))
    assert r.status_code == 201
    assert r.json()["reference"].endswith("-0001")


def test_combined_filters(client, sample_customer):
    today = date.today().isoformat()
    client.post("/orders", json=_order_payload(sample_customer.id, date=today))

    resp = client.get(f"/orders?date={today}&status=PENDING&customer_id={sample_customer.id}")
    assert resp.status_code == 200
    for o in resp.json():
        assert o["date"] == today
        assert o["status"] == "PENDING"
        assert o["customer_id"] == str(sample_customer.id)


def test_shipped_rejected_for_pickup_order(client, sample_customer):
    r = client.post("/orders", json=_order_payload(sample_customer.id))
    order_id = r.json()["id"]
    client.patch(f"/orders/{order_id}/status", json={"status": "CONFIRMED"})

    resp = client.patch(f"/orders/{order_id}/status", json={"status": "SHIPPED"})
    assert resp.status_code == 422


def test_ready_for_pickup_rejected_for_shipping_order(client, sample_customer):
    r = client.post("/orders", json=_order_payload(
        sample_customer.id,
        delivery_type="SHIPPING",
        shipping_address="Via Roma 1, Milano",
    ))
    order_id = r.json()["id"]
    client.patch(f"/orders/{order_id}/status", json={"status": "CONFIRMED"})

    resp = client.patch(f"/orders/{order_id}/status", json={"status": "READY_FOR_PICKUP"})
    assert resp.status_code == 422


def test_shipped_accepted_for_shipping_order(client, sample_customer):
    r = client.post("/orders", json=_order_payload(
        sample_customer.id,
        delivery_type="SHIPPING",
        shipping_address="Via Roma 1, Milano",
    ))
    order_id = r.json()["id"]
    client.patch(f"/orders/{order_id}/status", json={"status": "CONFIRMED"})

    resp = client.patch(f"/orders/{order_id}/status", json={"status": "SHIPPED"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "SHIPPED"


def test_ready_for_pickup_accepted_for_pickup_order(client, sample_customer):
    r = client.post("/orders", json=_order_payload(sample_customer.id))
    order_id = r.json()["id"]
    client.patch(f"/orders/{order_id}/status", json={"status": "CONFIRMED"})

    resp = client.patch(f"/orders/{order_id}/status", json={"status": "READY_FOR_PICKUP"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "READY_FOR_PICKUP"
