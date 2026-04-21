import uuid


def test_create_product_success(client):
    resp = client.post("/products", json={"name": "Yoga Mat", "price": "29.99", "stock": 20})
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "Yoga Mat"
    assert float(data["price"]) == 29.99
    assert data["stock"] == 20
    assert "id" in data


def test_create_product_zero_price_and_stock(client):
    resp = client.post("/products", json={"name": "Free Item", "price": "0.00", "stock": 0})
    assert resp.status_code == 201


def test_create_product_negative_price(client):
    resp = client.post("/products", json={"name": "Bad", "price": "-1.00", "stock": 10})
    assert resp.status_code == 422


def test_create_product_negative_stock(client):
    resp = client.post("/products", json={"name": "Bad", "price": "10.00", "stock": -5})
    assert resp.status_code == 422


def test_create_product_missing_fields(client):
    resp = client.post("/products", json={"name": "Incomplete"})
    assert resp.status_code == 422


def test_list_products_empty(client):
    resp = client.get("/products")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_list_products_non_empty(client, sample_product):
    resp = client.get("/products")
    assert resp.status_code == 200
    ids = [p["id"] for p in resp.json()]
    assert str(sample_product.id) in ids


def test_get_product_success(client, sample_product):
    resp = client.get(f"/products/{sample_product.id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == str(sample_product.id)


def test_get_product_not_found(client):
    resp = client.get(f"/products/{uuid.uuid4()}")
    assert resp.status_code == 404


def test_update_product_success(client, sample_product):
    resp = client.put(f"/products/{sample_product.id}", json={"name": "Trail Shoes", "stock": 30})
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == "Trail Shoes"
    assert data["stock"] == 30
    assert float(data["price"]) == float(sample_product.price)


def test_update_product_negative_price(client, sample_product):
    resp = client.put(f"/products/{sample_product.id}", json={"price": "-5.00"})
    assert resp.status_code == 422


def test_update_product_negative_stock(client, sample_product):
    resp = client.put(f"/products/{sample_product.id}", json={"stock": -1})
    assert resp.status_code == 422


def test_update_product_not_found(client):
    resp = client.put(f"/products/{uuid.uuid4()}", json={"name": "Ghost"})
    assert resp.status_code == 404


def test_delete_product_success(client, test_db):
    from decimal import Decimal
    from app.models.product import Product
    p = Product(name="To Delete", price=Decimal("5.00"), stock=1)
    test_db.add(p)
    test_db.flush()

    resp = client.delete(f"/products/{p.id}")
    assert resp.status_code == 204

    resp2 = client.get(f"/products/{p.id}")
    assert resp2.status_code == 404


def test_delete_product_not_found(client):
    resp = client.delete(f"/products/{uuid.uuid4()}")
    assert resp.status_code == 404
