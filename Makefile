.PHONY: up down seed test lint docs ci dev clean

up:
	docker compose up -d
	@echo "API: http://localhost:8000/docs"

down:
	docker compose down

seed:
	python scripts/seed_warehouse.py

dev:
	uvicorn src.main:app --reload --port 8000

test:
	python -m pytest tests/ -v --tb=short

lint:
	ruff check src/ tests/

docs:
	@echo "Opening Swagger UI..."
	open http://localhost:8000/docs

ci: lint test
	@echo "CI pipeline passed."

clean:
	docker compose down -v
	rm -f data/warehouse.duckdb
