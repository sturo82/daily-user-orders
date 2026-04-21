# order-management-api

Backend per gestione ordini giornalieri. FastAPI + PostgreSQL + Elasticsearch (opzionale, fallback su ILIKE).

Python 3.12, SQLAlchemy 2.x, Alembic, Pydantic v2, pytest. Coverage al 100% con branch coverage.


## Setup

`make init` builda, migra e carica i dati di esempio. `make reset` fa lo stesso ma cancella prima i volumi (utile se qualcosa si è rotto).

```bash
make init     # prima installazione
make reset    # ricrea tutto da zero
```

API su `http://localhost:8000`. Swagger con flussi di test guidati su `/docs`.

Senza Docker serve PostgreSQL attivo, ES è opzionale:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

Per la produzione c'è `docker-compose.prod.yml` — non include ES, si aspetta un cluster esterno via env vars.

`make help` per la lista completa dei comandi.


## Cosa fa

CRUD su clienti, prodotti e ordini. Gli ordini hanno una state machine (PENDING → CONFIRMED → SHIPPED/READY_FOR_PICKUP → DELIVERED/PICKED_UP, con CANCELLED raggiungibile da PENDING e CONFIRMED) e vincoli sul delivery type. Items come sotto-risorsa degli ordini con gestione automatica dello stock. Ricerca testuale su reference e notes.

Swagger UI (`/docs`) ha tutti i dettagli, gli esempi precompilati e i flussi di test passo passo.


## Come è organizzato

Layering classico: routers → services → repositories → models. Gli schemas Pydantic validano input/output, le eccezioni di dominio vengono mappate ai codici HTTP da exception handler in `main.py`.

I repository isolano le query SQL dai service — nei unit test i repository sono mockati e i test girano senza database. Le migrazioni sono in `alembic/versions/`, il seed in `app/seed.py` (idempotente, se i dati ci sono già non fa nulla).


## Test

```bash
make test                    # tutti i test
make coverage                # con coverage al 100%
make coverage COV_MIN=87     # soglia custom
make ci                      # build + migrate + test (per CI)
```

Ogni run crea un database effimero (`orders_test_<hash>`) e lo droppa alla fine, quindi più persone possono lanciare i test in parallelo sullo stesso Postgres. Ogni test è isolato con transaction rollback.

I test di concorrenza (`test_concurrent_stock_updates`) sono un caso a parte — usano connessioni separate con commit reali perché `SELECT FOR UPDATE` funziona solo tra connessioni diverse.


## Transizioni di stato ordini

Le transizioni sono in `ALLOWED_TRANSITIONS` dentro `app/services/order_service.py`. Per aggiungere o modificare transizioni basta toccare quel dizionario:

```
PENDING ──→ CONFIRMED ──→ SHIPPED ──→ DELIVERED
   │              │
   │              └──→ READY_FOR_PICKUP ──→ PICKED_UP
   │              │
   │              └──→ CANCELLED
   └──→ CANCELLED
```

SHIPPED è permesso solo se `delivery_type == SHIPPING`, READY_FOR_PICKUP solo se `delivery_type == PICKUP`. Gli stati terminali (DELIVERED, PICKED_UP, CANCELLED) non hanno transizioni in uscita.

Per aggiungere uno stato: aggiungi il valore all'enum `OrderStatus` in `app/models/enums.py`, poi aggiungi la riga corrispondente in `ALLOWED_TRANSITIONS`. Se serve un vincolo sul delivery_type, aggiungilo nella funzione `update_order_status` subito sotto il dizionario. Crea una migrazione Alembic per aggiornare l'enum nel DB.

Le transizioni esplicite servono a evitare che un ordine finisca in uno stato inconsistente — senza, nulla impedirebbe di marcare un ordine PENDING come DELIVERED saltando la conferma, o di marcare SHIPPED un ordine che è da ritirare in negozio. Il dizionario rende le regole dichiarative e centralizzate: se una transizione non è nel set, è vietata.


## Perché certe scelte

Lo stock usa `SELECT FOR UPDATE` (pessimistic locking) perché per lo stock la correttezza viene prima del throughput. Il lock dura pochi ms, l'impatto è trascurabile.

ES è opzionale con fallback su ILIKE — l'app funziona anche senza, utile in dev/test e se ES va giù in prod.

Le transizioni di stato sono in un dizionario `ALLOWED_TRANSITIONS` con vincoli sul delivery type (SHIPPED solo per SHIPPING, READY_FOR_PICKUP solo per PICKUP).

Il reference (`ORD-YYYYMMDD-NNNN`) è generato con `MAX()` sul prefisso del giorno. Semplice, leggibile, si resetta ogni giorno. Con volumi alti servirebbe una sequence.

La validazione `shipping_address` obbligatorio per SHIPPING è nel model_validator Pydantic, non nel service — è validazione dell'input, non business logic.

Gli items si possono solo aggiungere o rimuovere, non modificare. Per cambiare quantità fai delete + re-add — due operazioni atomiche con gestione stock chiara, invece di calcolare delta.


## Env vars

In `.env.example`. `DATABASE_URL`, `ELASTICSEARCH_HOST`, `ELASTICSEARCH_PORT`, `ELASTICSEARCH_INDEX`.

`ELASTICSEARCH_INDEX` è un singolo indice — al momento viene indicizzato solo il contenuto degli ordini (reference e notes). Se servisse indicizzare anche prodotti o clienti, basta replicare il pattern di `SearchService` con un indice per tipo.
