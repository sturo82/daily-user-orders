import os
import uuid
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, text

_BASE_DB_URL = os.environ.get("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/orders")
_TEST_DB_NAME = f"orders_test_{uuid.uuid4().hex[:8]}"

# Replace the last path segment with our ephemeral db name
_TEST_DB_URL = _BASE_DB_URL.rsplit("/", 1)[0] + f"/{_TEST_DB_NAME}"


def _make_session_factory(engine):
    from sqlalchemy.orm import sessionmaker
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session")
def db_engine():
    admin_engine = create_engine(_BASE_DB_URL, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as conn:
        conn.execute(text(f"CREATE DATABASE {_TEST_DB_NAME}"))
    admin_engine.dispose()

    engine = create_engine(_TEST_DB_URL)
    from app.database import Base
    Base.metadata.create_all(bind=engine)
    yield engine
    engine.dispose()

    # Drop the ephemeral database
    admin_engine = create_engine(_BASE_DB_URL, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as conn:
        conn.execute(text(
            f"SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '{_TEST_DB_NAME}'"
        ))
        conn.execute(text(f"DROP DATABASE {_TEST_DB_NAME}"))
    admin_engine.dispose()


@pytest.fixture
def test_db(db_engine):
    SessionLocal = _make_session_factory(db_engine)
    connection = db_engine.connect()
    transaction = connection.begin()
    session = SessionLocal(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(test_db):
    from app.database import get_db
    from app.main import app
    from fastapi.testclient import TestClient

    def override_get_db():
        try:
            yield test_db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def sample_customer(test_db):
    from app.models.customer import Customer
    customer = Customer(
        first_name="Mario",
        last_name="Rossi",
        email="mario.rossi@example.com",
        phone="+39 02 1234567",
    )
    test_db.add(customer)
    test_db.flush()
    test_db.refresh(customer)
    return customer


@pytest.fixture
def sample_product(test_db):
    from app.models.product import Product
    product = Product(name="Running Shoes", price=Decimal("89.99"), stock=50)
    test_db.add(product)
    test_db.flush()
    test_db.refresh(product)
    return product


@pytest.fixture
def sample_order(test_db, sample_customer):
    from app.models.enums import DeliveryType, OrderStatus
    from app.models.order import Order
    order = Order(
        customer_id=sample_customer.id,
        reference=f"ORD-{date.today().strftime('%Y%m%d')}-{str(uuid.uuid4())[:4].upper()}",
        date=date.today(),
        status=OrderStatus.PENDING,
        delivery_type=DeliveryType.PICKUP,
    )
    test_db.add(order)
    test_db.flush()
    test_db.refresh(order)
    return order
