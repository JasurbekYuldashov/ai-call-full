# AI Call — dev tasks
.PHONY: help up down logs restart build migrate seed shell-be shell-db lint test fmt

help:
	@echo "make up        — Stack ishga tushirish (docker compose)"
	@echo "make down      — To'xtatish"
	@echo "make logs      — Loglarni kuzatish"
	@echo "make restart   — Qayta ishga tushirish"
	@echo "make build     — Imageslarni qayta build"
	@echo "make migrate   — Alembic migratsiya"
	@echo "make seed      — Default admin + demo data"
	@echo "make shell-be  — Backend container ichida bash"
	@echo "make shell-db  — psql to postgres"
	@echo "make lint      — ruff + mypy + eslint + tsc"
	@echo "make test      — pytest + vitest"
	@echo "make fmt       — black + ruff format + prettier"

up:
	docker compose up -d postgres redis minio
	@echo "  ✓ Postgres: localhost:5432"
	@echo "  ✓ Redis:    localhost:6379"
	@echo "  ✓ MinIO:    http://localhost:9001"
	@echo ""
	@echo "Backend:  cd backend && uvicorn app.main:app --reload"
	@echo "Web:      cd web && pnpm dev"

down:
	docker compose down

logs:
	docker compose logs -f --tail=100

restart:
	docker compose restart backend web

build:
	docker compose build --no-cache

migrate:
	docker compose exec backend alembic upgrade head

seed:
	docker compose exec backend python -m scripts.seed

shell-be:
	docker compose exec backend bash

shell-db:
	docker compose exec postgres psql -U $${POSTGRES_USER:-aicall} -d $${POSTGRES_DB:-aicall}

lint:
	cd backend && ruff check . && mypy app
	cd web && pnpm lint && pnpm tsc --noEmit

test:
	cd backend && pytest -q
	cd web && pnpm test

fmt:
	cd backend && ruff format . && ruff check --fix .
	cd web && pnpm format
