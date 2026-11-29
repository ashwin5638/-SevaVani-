# SevaVani

Hands-free voice field assistant for ASHA / Anganwadi workers.

## Quick Start

```bash
# 1. Clone and setup
git clone <repo> sevavani && cd sevavani
cp .env.example .env

# 2. Start infrastructure
docker compose up -d

# 3. Backend setup
cd apps/api
uv sync
uv run alembic upgrade head
uv run python scripts/seed.py
cd ../..

# 4. Mobile setup
cd apps/mobile && pnpm install && cd ../..

# 5. Run backend
cd apps/api && uv run uvicorn app.main:app --reload --port 8000

# 6. Run mobile (separate terminal)
cd apps/mobile && npx expo run:android
```

See [STRUCTURE.md](STRUCTURE.md) for complete documentation.