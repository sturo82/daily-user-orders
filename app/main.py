from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.exceptions import (
    DuplicateEmailException,
    InsufficientStockException,
    InvalidStatusTransitionException,
    NotFoundException,
)
from app.routers import customers, items, orders, products


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


API_DESCRIPTION = """
## Come testare i flussi

Usa **Try it out** su ogni endpoint per testare. Segui questi flussi in ordine.

### Flusso 1: Ordine con spedizione

1. **POST /customers** — crea un cliente, copia l'`id` dalla risposta
2. **POST /products** — crea un prodotto con stock > 0, copia l'`id`
3. **POST /orders** — crea un ordine con `delivery_type: SHIPPING` e `shipping_address` (usa il customer_id del punto 1)
4. **POST /orders/{id}/items** — aggiungi un item (usa order_id e product_id). Verifica che lo stock del prodotto sia decrementato con GET /products/{id}
5. **PATCH /orders/{id}/status** — transizione PENDING → CONFIRMED → SHIPPED → DELIVERED

### Flusso 2: Ordine con ritiro

1. Usa un cliente e prodotto già creati
2. **POST /orders** — `delivery_type: PICKUP`, senza `shipping_address`
3. **PATCH /orders/{id}/status** — PENDING → CONFIRMED → READY_FOR_PICKUP → PICKED_UP

### Flusso 3: Gestione stock

1. Crea un prodotto con `stock: 2`
2. Aggiungi un item con `quantity: 2` — stock diventa 0
3. Prova ad aggiungere un altro item con `quantity: 1` — deve ritornare **409** (stock insufficiente)
4. Rimuovi l'item con DELETE — stock torna a 2

### Flusso 4: Errori attesi

- POST /orders con `delivery_type: SHIPPING` senza `shipping_address` → **422**
- POST /customers con email già esistente → **409**
- PATCH /orders/{id}/status da PENDING a DELIVERED → **422** (transizione non valida)
- PATCH /orders/{id}/status SHIPPED su ordine PICKUP → **422**

### Ricerca

1. Crea un ordine con `notes: "fragile, maneggiare con cura"`
2. **GET /orders** con il parametro `search` = `fragile` — deve ritornare l'ordine appena creato
3. Prova con `search` = `xyz` — deve ritornare lista vuota
"""


def create_app() -> FastAPI:
    application = FastAPI(
        title="Order Management API",
        description=API_DESCRIPTION,
        version="1.0.0",
        lifespan=lifespan,
        openapi_tags=[
            {"name": "customers", "description": "Gestione clienti"},
            {"name": "orders", "description": "Gestione ordini, filtri per data/cliente/stato e ricerca testuale"},
            {"name": "products", "description": "Catalogo prodotti con gestione stock"},
            {"name": "items", "description": "Items degli ordini — aggiunta e rimozione con gestione automatica dello stock"},
        ],
    )

    @application.exception_handler(NotFoundException)
    async def not_found_handler(request, exc: NotFoundException):
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @application.exception_handler(InsufficientStockException)
    async def conflict_handler(request, exc: InsufficientStockException):
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @application.exception_handler(DuplicateEmailException)
    async def duplicate_email_handler(request, exc: DuplicateEmailException):
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @application.exception_handler(InvalidStatusTransitionException)
    async def invalid_transition_handler(request, exc: InvalidStatusTransitionException):
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    application.include_router(customers.router)
    application.include_router(orders.router)
    application.include_router(products.router)
    application.include_router(items.router)

    return application


app = create_app()
