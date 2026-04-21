import sys
import uuid
from datetime import date, timedelta
from decimal import Decimal

from app.database import SessionLocal
from app.models.customer import Customer
from app.models.enums import DeliveryType, OrderStatus
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.product import Product

SEED_SENTINEL_EMAIL = "mario.rossi@example.com"


def already_seeded(db) -> bool:
    return db.query(Customer).filter_by(email=SEED_SENTINEL_EMAIL).first() is not None


def seed_all(db) -> None:
    today = date.today()

    customers = [
        Customer(id=uuid.uuid4(), first_name="Mario", last_name="Rossi", email="mario.rossi@example.com", phone="+39 02 1234567"),
        Customer(id=uuid.uuid4(), first_name="Laura", last_name="Bianchi", email="laura.bianchi@example.com", phone="+39 06 9876543"),
        Customer(id=uuid.uuid4(), first_name="Giovanni", last_name="Ferrari", email="giovanni.ferrari@example.com"),
        Customer(id=uuid.uuid4(), first_name="Sofia", last_name="Esposito", email="sofia.esposito@example.com"),
        Customer(id=uuid.uuid4(), first_name="Marco", last_name="Conti", email="marco.conti@example.com"),
    ]
    db.add_all(customers)

    products = [
        Product(id=uuid.uuid4(), name="Scarpe da running Nike Air", price=Decimal("129.99"), stock=45),
        Product(id=uuid.uuid4(), name="Zaino sportivo 30L", price=Decimal("59.90"), stock=30),
        Product(id=uuid.uuid4(), name="Borraccia termica 750ml", price=Decimal("24.99"), stock=80),
        Product(id=uuid.uuid4(), name="Guanti da ciclismo", price=Decimal("19.90"), stock=60),
        Product(id=uuid.uuid4(), name="Casco MTB", price=Decimal("89.00"), stock=20),
        Product(id=uuid.uuid4(), name="Tappetino yoga antiscivolo", price=Decimal("34.50"), stock=55),
        Product(id=uuid.uuid4(), name="Kettlebell 16kg", price=Decimal("49.90"), stock=15),
        Product(id=uuid.uuid4(), name="Fascia cardio Polar H10", price=Decimal("79.99"), stock=25),
        Product(id=uuid.uuid4(), name="Corda per saltare professionale", price=Decimal("14.90"), stock=70),
        Product(id=uuid.uuid4(), name="Occhiali da sole sportivi", price=Decimal("54.00"), stock=0),
    ]
    db.add_all(products)
    db.flush()

    # 8 orders spread over the last 30 days, mixed statuses and delivery types
    order_configs = [
        # (days_ago, status, delivery_type, shipping_address, shipping_cost, notes, customer_idx)
        (28, OrderStatus.DELIVERED,  DeliveryType.SHIPPING, "Via Roma 12, Milano",       Decimal("5.90"),  None,                          0),
        (21, OrderStatus.PICKED_UP,  DeliveryType.PICKUP,   None,                        Decimal("0.00"),  "Ritiro in negozio confermato", 1),
        (14, OrderStatus.SHIPPED,    DeliveryType.SHIPPING, "Corso Venezia 8, Torino",   Decimal("5.90"),  None,                          2),
        (14, OrderStatus.CONFIRMED,  DeliveryType.PICKUP,   None,                        Decimal("0.00"),  None,                          3),
        (7,  OrderStatus.CONFIRMED,  DeliveryType.SHIPPING, "Via Napoli 33, Roma",       Decimal("5.90"),  "Consegna urgente",            4),
        (5,  OrderStatus.PENDING,    DeliveryType.SHIPPING, "Viale Toscana 5, Firenze",  Decimal("5.90"),  None,                          0),
        (3,  OrderStatus.PENDING,    DeliveryType.PICKUP,   None,                        Decimal("0.00"),  None,                          1),
        (1,  OrderStatus.PENDING,    DeliveryType.SHIPPING, "Via Po 17, Bologna",        Decimal("5.90"),  "Fragile",                     2),
    ]

    # Track reference counters per date
    ref_counters: dict[str, int] = {}
    orders = []
    for days_ago, status, delivery_type, shipping_address, shipping_cost, notes, cust_idx in order_configs:
        order_date = today - timedelta(days=days_ago)
        date_str = order_date.strftime("%Y%m%d")
        ref_counters[date_str] = ref_counters.get(date_str, 0) + 1
        reference = f"ORD-{date_str}-{ref_counters[date_str]:04d}"

        order = Order(
            id=uuid.uuid4(),
            customer_id=customers[cust_idx].id,
            reference=reference,
            date=order_date,
            status=status,
            delivery_type=delivery_type,
            shipping_address=shipping_address,
            shipping_cost=shipping_cost,
            notes=notes,
        )
        orders.append(order)

    db.add_all(orders)
    db.flush()

    # ~15 items (1-3 per order), stock decremented consistently
    items_config = [
        # (order_idx, product_idx, quantity)
        (0, 0, 1),  # scarpe running
        (0, 2, 2),  # borraccia x2
        (1, 5, 1),  # tappetino yoga
        (1, 8, 1),  # corda salto
        (2, 1, 1),  # zaino
        (2, 3, 2),  # guanti x2
        (3, 6, 1),  # kettlebell
        (3, 4, 1),  # casco
        (3, 7, 1),  # fascia cardio
        (4, 0, 1),  # scarpe running
        (4, 1, 1),  # zaino
        (5, 2, 1),  # borraccia
        (5, 8, 3),  # corda x3
        (6, 5, 1),  # tappetino
        (7, 3, 1),  # guanti
    ]

    for order_idx, product_idx, quantity in items_config:
        item = OrderItem(
            id=uuid.uuid4(),
            order_id=orders[order_idx].id,
            product_id=products[product_idx].id,
            quantity=quantity,
        )
        db.add(item)
        products[product_idx].stock -= quantity


if __name__ == "__main__":
    db = SessionLocal()
    try:
        if already_seeded(db):
            print("Database già popolato, skip.")
            sys.exit(0)
        seed_all(db)
        db.commit()
        print("Seed completato.")
    except Exception as e:
        db.rollback()
        print(f"Seed fallito: {e}")
        sys.exit(1)
    finally:
        db.close()
