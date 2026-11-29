infra-up:
	docker compose up -d
infra-down:
	docker compose down
api:
	cd apps/api && uv run uvicorn app.main:app --reload --port 8000 --host 0.0.0.0
worker:
	cd apps/api && uv run celery -A app.pipeline.celery_app worker -l info
migrate:
	cd apps/api && uv run alembic upgrade head
db-shell:
	docker compose exec postgres psql -U sevavani -d sevavani
db-backup:
	docker compose exec -T postgres pg_dump -U sevavani sevavani > backup_$$(date +%F).sql
seed:
	cd apps/api && uv run python scripts/seed.py
mobile:
	cd apps/mobile && npx expo start --dev-client
android:
	cd apps/mobile && npx expo run:android
test:
	cd apps/api && uv run pytest
	cd apps/mobile && pnpm test
lint:
	cd apps/api && uv run ruff check .
	cd apps/mobile && pnpm lint
typecheck:
	cd apps/api && uv run mypy app
	cd apps/mobile && pnpm tsc --noEmit