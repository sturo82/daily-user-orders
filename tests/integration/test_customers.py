import uuid


def test_create_customer_success(client):
    resp = client.post("/customers", json={
        "first_name": "Luca",
        "last_name": "Bianchi",
        "email": "luca.bianchi@example.com",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "luca.bianchi@example.com"
    assert data["first_name"] == "Luca"
    assert data["phone"] is None
    assert "id" in data


def test_create_customer_with_phone(client):
    resp = client.post("/customers", json={
        "first_name": "Anna",
        "last_name": "Verdi",
        "email": "anna.verdi@example.com",
        "phone": "+39 06 9876543",
    })
    assert resp.status_code == 201
    assert resp.json()["phone"] == "+39 06 9876543"


def test_create_customer_duplicate_email(client, sample_customer):
    resp = client.post("/customers", json={
        "first_name": "Altro",
        "last_name": "Utente",
        "email": sample_customer.email,
    })
    assert resp.status_code == 409


def test_create_customer_missing_fields(client):
    resp = client.post("/customers", json={"first_name": "Solo"})
    assert resp.status_code == 422


def test_create_customer_invalid_email(client):
    resp = client.post("/customers", json={
        "first_name": "Test",
        "last_name": "User",
        "email": "not-an-email",
    })
    assert resp.status_code == 422


def test_list_customers_empty(client):
    resp = client.get("/customers")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_list_customers_non_empty(client, sample_customer):
    resp = client.get("/customers")
    assert resp.status_code == 200
    ids = [c["id"] for c in resp.json()]
    assert str(sample_customer.id) in ids


def test_get_customer_success(client, sample_customer):
    resp = client.get(f"/customers/{sample_customer.id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == str(sample_customer.id)


def test_get_customer_not_found(client):
    resp = client.get(f"/customers/{uuid.uuid4()}")
    assert resp.status_code == 404


def test_update_customer_success(client, sample_customer):
    resp = client.put(f"/customers/{sample_customer.id}", json={"first_name": "Giuseppe"})
    assert resp.status_code == 200
    assert resp.json()["first_name"] == "Giuseppe"
    assert resp.json()["email"] == sample_customer.email


def test_update_customer_same_email(client, sample_customer):
    resp = client.put(f"/customers/{sample_customer.id}", json={"email": sample_customer.email})
    assert resp.status_code == 200
    assert resp.json()["email"] == sample_customer.email


def test_update_customer_new_email(client, sample_customer):
    resp = client.put(f"/customers/{sample_customer.id}", json={"email": "nuova.email@example.com"})
    assert resp.status_code == 200
    assert resp.json()["email"] == "nuova.email@example.com"


def test_update_customer_duplicate_email(client, sample_customer, test_db):
    from app.models.customer import Customer
    other = Customer(first_name="X", last_name="Y", email="other.unique@example.com")
    test_db.add(other)
    test_db.flush()

    resp = client.put(f"/customers/{other.id}", json={"email": sample_customer.email})
    assert resp.status_code == 409


def test_update_customer_not_found(client):
    resp = client.put(f"/customers/{uuid.uuid4()}", json={"first_name": "Ghost"})
    assert resp.status_code == 404


def test_delete_customer_success(client, test_db):
    from app.models.customer import Customer
    c = Customer(first_name="Da", last_name="Eliminare", email="delete.me@example.com")
    test_db.add(c)
    test_db.flush()

    resp = client.delete(f"/customers/{c.id}")
    assert resp.status_code == 204

    resp2 = client.get(f"/customers/{c.id}")
    assert resp2.status_code == 404


def test_delete_customer_not_found(client):
    resp = client.delete(f"/customers/{uuid.uuid4()}")
    assert resp.status_code == 404
