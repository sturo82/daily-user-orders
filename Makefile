.PHONY: help up down clean build migrate seed init reset test coverage logs ci

COV_MIN ?= 100

define check_docker
	@docker info > /dev/null 2>&1 || (echo "Error: Docker non è in esecuzione. Avvia Docker e riprova." && exit 1)
endef

help: ## Mostra questo help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

up: ## Avvia i container
	$(check_docker)
	docker compose up -d

down: ## Ferma i container
	$(check_docker)
	docker compose down

clean: ## Ferma tutto e cancella i volumi
	$(check_docker)
	docker compose down -v

build: ## Rebuilda e avvia
	$(check_docker)
	docker compose up --build -d

migrate: ## Esegue le migrazioni Alembic
	docker compose exec api alembic upgrade head

seed: ## Carica i dati di esempio
	docker compose exec api python -m app.seed

test: ## Lancia i test
	docker compose exec api pytest

define check_cov_min
	@if [ $(COV_MIN) -gt 100 ] 2>/dev/null; then echo "Error: COV_MIN non può superare 100 (ricevuto $(COV_MIN))." && exit 1; fi
	@if [ $(COV_MIN) -lt 0 ] 2>/dev/null; then echo "Error: COV_MIN non può essere negativo (ricevuto $(COV_MIN))." && exit 1; fi
endef

coverage: ## Test con coverage report (default 100%, override: make coverage COV_MIN=87)
	$(check_cov_min)
	docker compose exec api pytest --cov=app --cov-report=term-missing --cov-fail-under=$(COV_MIN)

logs: ## Segui i log dei container
	docker compose logs -f

init: build ## Prima installazione: build + migrate + seed
	@echo "Waiting for Postgres to be ready..."
	@sleep 5
	$(MAKE) migrate
	$(MAKE) seed

reset: clean init ## Ricrea tutto da zero (cancella volumi + init)

ci: clean build ## Build + migrate + test con coverage gate (default 100%, override: make ci COV_MIN=87)
	@echo "Waiting for Postgres to be ready..."
	@sleep 5
	$(MAKE) migrate
	$(MAKE) coverage
