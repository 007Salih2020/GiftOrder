PYTHON ?= python3
VENV ?= .venv
BIN := $(VENV)/bin
PIP := $(BIN)/pip
PY := $(BIN)/python
ALEMBIC := $(BIN)/alembic
PYTEST := $(BIN)/pytest
RUFF := $(BIN)/ruff
BANDIT := $(BIN)/bandit
PIP_AUDIT := $(BIN)/pip-audit
UVICORN := $(BIN)/uvicorn

.PHONY: install run test lint security-scan migrate docker-build docker-run hash-pw

install:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

run:
	./start.sh

test:
	$(PYTEST)

lint:
	$(RUFF) check .

security-scan:
	$(BANDIT) -r app scripts ui.py
	$(PIP_AUDIT) -r requirements.txt

migrate:
	$(ALEMBIC) upgrade head

docker-build:
	docker build -t gift-order-app .

docker-run:
	docker run --env-file .env -p 8002:8002 gift-order-app

hash-pw:
	$(PY) scripts/create_admin_hash.py
