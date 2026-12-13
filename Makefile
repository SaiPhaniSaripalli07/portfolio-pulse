.PHONY: setup check data ingest api web

setup:
	cd backend && uv sync
	cd frontend && npm install

check:
	cd backend && uv run python scripts/check_keys.py

data:
	cd backend && uv run python scripts/generate_contracts.py
	cd backend && uv run python -m app.ingest

ingest:
	cd backend && uv run python -m app.ingest

api:
	cd backend && uv run uvicorn app.main:app --reload --port 8000

web:
	cd frontend && npm run dev
