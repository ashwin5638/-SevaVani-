# SevaVani

Hands-free voice field assistant for ASHA / Anganwadi workers.  
Workers record short voice notes; the backend transcribes, extracts structured visit data, evaluates clinical rules, and surfaces alerts and tasks in the mobile app.

> **Detailed documentation:** See [STRUCTURE.md](STRUCTURE.md) for architecture, data model, clinical rules, roadmap, and deployment notes.

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Tech Stack](#tech-stack)
- [Repository Structure](#repository-structure)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Environment Configuration](#environment-configuration)
- [Running the Project](#running-the-project)
- [Mobile App Notes](#mobile-app-notes)
- [API Overview](#api-overview)
- [Testing and Quality](#testing-and-quality)
- [Troubleshooting](#troubleshooting)
- [Security & Privacy](#security--privacy)

---

## Overview

SevaVani is a monorepo with:

- **Mobile app** (`apps/mobile`): Expo / React Native Android app for field workers.
- **API** (`apps/api`): FastAPI backend with PostgreSQL, Redis, Celery, and AI pipeline providers.
- **Infra**: Docker Compose for local Postgres/Redis/API/worker.

The mobile app is an online client. Records are stored in PostgreSQL; the app uses API calls and short-lived query caching.

---

## Key Features

- **Auth**: Email/password registration and login; OTP endpoints also present; JWT access + refresh tokens.
- **Voice notes**: Record, upload, process, review extracted fields, confirm.
- **Voice query**: Ask spoken questions and receive answers.
- **Field workflows**: Households, beneficiaries, visits, vaccinations, tasks, alerts, shift summaries.
- **Clinical rules**: Deterministic rule evaluation for safety-critical alerts (LLM extracts, rules decide).
- **Push/reminders**: Device token registration and reminder-related services.
- **i18n**: Mobile locales include English, Hindi, Telugu, Marathi, Tamil.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Mobile | Expo SDK, React Native, TypeScript, Expo Router, TanStack Query, Zustand, i18next |
| Backend | Python 3.12, FastAPI, Uvicorn/Gunicorn, Pydantic |
| Data | PostgreSQL 16, SQLAlchemy 2.0 (async), asyncpg, Alembic |
| Async jobs | Celery, Redis |
| Storage | Local storage in dev (`USE_LOCAL_STORAGE=true`), S3/MinIO-capable design |
| AI/Voice | Groq Whisper STT, Claude extraction (server-side only) |
| Tooling | `uv`, `ruff`, `mypy`, `pytest`, `pnpm`, ESLint, TypeScript |

---

## Repository Structure

```text
.
├── apps/
│   ├── api/                    # FastAPI backend, Celery worker, Alembic, tests
│   │   ├── app/
│   │   │   ├── api/v1/         # HTTP routes
│   │   │   ├── core/           # config, security, deps, errors, logging
│   │   │   ├── db/             # models, session, base
│   │   │   ├── schemas/        # Pydantic request/response models
│   │   │   ├── services/       # business logic
│   │   │   ├── clinical/       # rule engine and rules JSON
│   │   │   └── pipeline/       # Celery tasks and provider integrations
│   │   ├── alembic/
│   │   ├── scripts/
│   │   └── tests/
│   └── mobile/                 # Expo React Native app
│       ├── src/
│       │   ├── app/            # Expo Router screens
│       │   ├── api/            # API client, generated types, queries
│       │   ├── components/
│       │   ├── hooks/
│       │   ├── i18n/
│       │   └── providers.tsx
│       ├── app.config.ts
│       └── package.json
├── docker-compose.yml          # Local infra: postgres, redis, api, worker
├── Makefile                    # Common dev shortcuts
├── .env.example                # Root env template
├── README.md                   # This file
└── STRUCTURE.md                # Detailed project/build/design guide
```

---

## Prerequisites

Install the following before running locally:

- **Docker Desktop** (for Postgres/Redis and optional containerized API)
- **Python 3.12+** and [`uv`](https://docs.astral.sh/uv/)
- **Node.js 20+** and **pnpm 9+**
- **Android Studio / Android SDK** for Android emulator or device builds
- **Expo tooling** as needed (`npx expo`, EAS CLI for cloud builds)

---

## Quick Start

### 1. Clone and configure

```bash
git clone <repo-url> seva-vani
cd seva-vani
cp .env.example apps/api/.env
```

> Review `apps/api/.env` and set required secrets/keys. For voice processing, set `GROQ_API_KEY`.

### 2. Start infrastructure

```bash
docker compose up -d
```

This starts Postgres and Redis (and API/worker services defined in `docker-compose.yml`, depending on your workflow).

### 3. Backend setup (local Python)

```bash
cd apps/api
uv sync
uv run alembic upgrade head
uv run python scripts/seed.py
```

### 4. Mobile setup

```bash
cd apps/mobile
pnpm install
```

Create `apps/mobile/.env` if needed:

```bash
EXPO_PUBLIC_API_URL=http://10.0.2.2:8000
```

Use the correct API URL for your target device (see [Mobile App Notes](#mobile-app-notes)).

### 5. Run services

Backend API (local):

```bash
cd apps/api
uv run uvicorn app.main:app --reload --port 8000 --host 0.0.0.0
```

Celery worker (separate terminal):

```bash
cd apps/api
uv run celery -A app.pipeline.celery_app worker -l info
```

Mobile app (separate terminal):

```bash
cd apps/mobile
pnpm start
# or
pnpm android
```

---

## Environment Configuration

### Root / API

Use `.env.example` as the base. Key variables:

| Variable | Purpose | Example / Default |
|---|---|---|
| `APP_ENV` | Environment mode | `development` |
| `PORT` | API port | `8000` |
| `DATABASE_URL` | Postgres connection | `postgresql+asyncpg://...` |
| `REDIS_URL` | Redis connection | `redis://localhost:6379/0` |
| `JWT_SECRET` | Access token secret | set a strong value |
| `JWT_REFRESH_SECRET` | Refresh token secret | set a strong value |
| `USE_LOCAL_STORAGE` | Local file storage for dev | `true` |
| `LOCAL_STORAGE_PATH` | Local storage path | `./local-storage` |
| `STT_PROVIDER` | Speech-to-text provider | `groq` |
| `GROQ_API_KEY` | Groq API key (server only) | *secret* |
| `GROQ_STT_MODEL` | Groq Whisper model | `whisper-large-v3` |
| `ANTHROPIC_API_KEY` | Extraction provider key | *secret* |

### Mobile

| Variable | Purpose | Notes |
|---|---|---|
| `EXPO_PUBLIC_API_URL` | API base URL used by mobile app | Must be reachable from emulator/device |

**Important:** Do not put AI provider keys in mobile env files. Mobile should call only your API.

---

## Running the Project

### Makefile shortcuts

```bash
make infra-up       # docker compose up -d
make infra-down     # docker compose down
make api            # run FastAPI locally
make worker         # run Celery worker
make migrate        # alembic upgrade head
make seed           # seed demo data
make mobile         # expo start --dev-client
make android        # expo run:android
make test           # API + mobile tests
make lint           # ruff + mobile lint
make typecheck      # mypy + mobile tsc
```

### Docker Compose services

`docker-compose.yml` defines:

- `postgres` (Postgres 16)
- `redis` (Redis 7)
- `api` (FastAPI container)
- `worker` (Celery worker container)

Check status:

```bash
docker compose ps
docker compose logs -f api
```

---

## Mobile App Notes

### API URL by target

| Target | `EXPO_PUBLIC_API_URL` |
|---|---|
| Android emulator | `http://10.0.2.2:8000` |
| iOS simulator | `http://localhost:8000` |
| Physical device (same Wi-Fi) | `http://<your-computer-lan-ip>:8000` |

After changing env, restart Expo with cache clear:

```bash
cd apps/mobile
npx expo start -c
```

### Development build

Voice/native features require an Expo **development build** (not Expo Go) when native modules are involved.

```bash
cd apps/mobile
pnpm prebuild
pnpm android
```

### App behavior notes

- The home screen gates on auth hydration + initialization before redirecting to login/dashboard.
- If you see stale auth behavior on an existing install, clear app data or reinstall the dev build.

---

## API Overview

Base URL (local): `http://localhost:8000`  
Docs: `http://localhost:8000/docs` (Swagger), `http://localhost:8000/redoc`

### Main route groups

| Prefix | Purpose |
|---|---|
| `/v1/auth` | Register, login, OTP, refresh, current worker |
| `/v1/workers` | Worker profile/management |
| `/v1/households` | Household listing/details |
| `/v1/beneficiaries` | Beneficiary records |
| `/v1/visits` | Visit records |
| `/v1/vaccinations` | Vaccination records/status |
| `/v1/voice-notes` | Upload, status, confirm extraction |
| `/v1/voice-query` | Spoken question answering |
| `/v1/tasks` | Due visits/vaccines/tasks |
| `/v1/alerts` | Risk alerts and acknowledgement |
| `/v1/summaries` | Shift summaries |
| `/v1/supervisor` | Supervisor-facing endpoints |
| `/v1/devices` | Device token registration |

> For the full contract, use the generated OpenAPI docs or `apps/api/openapi.json`.

---

## Testing and Quality

### API

```bash
cd apps/api
uv run pytest
uv run ruff check .
uv run mypy app
```

### Mobile

```bash
cd apps/mobile
pnpm test
pnpm lint
pnpm typecheck
```

---

## Troubleshooting

### App goes to dashboard before login

- Ensure you’re on the latest code (home screen waits for auth hydration + initialization).
- Clear app storage / reinstall the dev app to remove stale persisted auth state.

### “Could not create account” / signup fails

- Verify `EXPO_PUBLIC_API_URL` is reachable from the device/emulator.
- Confirm API is running: `GET http://localhost:8000/health`.
- Check backend logs: `docker compose logs -f api`.
- Validation/network errors should be surfaced in the mobile alert; if you still get a generic message, reload the app after updating client code.

### Physical device cannot reach API

- Use your computer’s LAN IP, not `localhost` or `10.0.2.2`.
- Ensure firewall allows inbound connections to port `8000`.
- Phone and computer must be on the same network.

### Android cleartext HTTP in dev

Development may use HTTP. `apps/mobile/app.config.ts` sets `usesCleartextTraffic` for Android dev builds; use HTTPS and remove cleartext in production.

---

## Security & Privacy

- **Never commit secrets** (`.env`, API keys, tokens, service accounts).
- Keep AI provider keys server-side only.
- Treat health data as sensitive: use TLS in production, secure backups, role-based access, and audit logging.
- Free-tier third-party STT may process audio outside your region; use only consented/demo data until production/privacy requirements are satisfied.
- SevaVani assists field workflows; it does **not** diagnose. Clinical decisions remain with qualified workers/clinicians.
