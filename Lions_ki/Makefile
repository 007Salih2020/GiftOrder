# Gift Order App - common dev commands

PYTHON ?= python3
PIP    ?= pip
PORT   ?= 8000

.PHONY: install run test lint security-scan migrate docker-build docker-run hash-pw clean

install:
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

run:
	uvicorn app.main:app --host 0.0.0.0 --port $(PORT) --reload

test:
	pytest -q

lint:
	ruff check app tests scripts

security-scan:
	bandit -r app -x tests
	pip-audit -r requirements.txt || true

migrate:
	alembic upgrade head

docker-build:
	docker build -t gift-order-app .

docker-run:
	docker run --env-file .env -p $(PORT):8000 gift-order-app

hash-pw:
	$(PYTHON) scripts/create_admin_hash.py

clean:
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -prune -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -prune -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -prune -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
