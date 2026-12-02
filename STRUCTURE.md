# SevaVani: Project Structure & Build Guide

Hands-free voice field assistant for ASHA / Anganwadi workers.
Platform: **Android app (React Native + TypeScript)** → **Python (FastAPI) backend** → **PostgreSQL in Docker**.

The app is a thin, online client. All records live in PostgreSQL, and the app has no local database.

---

## 1. Tech Stack at a Glance

| Layer | Choice | Why |
|---|---|---|
| Mobile app | React Native (Expo SDK with **Development Builds**, Android only) + TypeScript | Native audio module works without ejecting; EAS builds the APK in the cloud |
| App data layer | **TanStack Query + axios**, talking only to the API | Caching, loading states and refetching without a local database |
| Upload retry | Audio file kept in app cache (`expo-file-system`) until the server confirms; "Retry upload" button | Handles weak signal without a queue or local DB |
| Backend API | **Python 3.12 + FastAPI** (async) + Uvicorn/Gunicorn | Best AI/ML ecosystem, auto-generated OpenAPI docs, Pydantic validation |
| ORM / migrations | **SQLAlchemy 2.0 (async) + asyncpg + Alembic** | Mature, typed, versioned migrations |
| Database | **PostgreSQL 16 running in Docker** (official `postgres:16` image + persistent volume) | Single source of truth. Identical setup on every laptop and the server |
| Job queue | **Celery + Redis** (lighter alternative: ARQ) | Async pipeline: transcribe, extract, risk check, notify |
| File storage | S3-compatible bucket (MinIO in Docker for development, AWS S3 `ap-south-1` for production) via `boto3` | Stores raw audio notes |
| Speech-to-Text | **Groq API, hosted Whisper** (`whisper-large-v3`, free tier, no card) via its OpenAI-compatible endpoint | Free, fast, and handles code-mixed speech reasonably. Free tier has rate limits and no SLA (see section 6A) |
| Structured extraction | **Claude API** (`anthropic` SDK) with JSON-schema tool use, validated by Pydantic | Turns a transcript into structured fields |
| Risk alerts | **Deterministic rule engine in Python** (`rules.v1.json` + `evaluate.py`) | Safety-critical decisions must NOT depend on an LLM |
| Text-to-Speech | On-device Android TTS (`expo-speech`) reads alert and answer text | Instant, no extra API call or cost |
| Auth | Phone OTP, then short-lived JWT + refresh token | ASHA workers already identify by mobile number |
| Push / reminders | FCM push from the server (Celery beat schedules reminders) + `expo-notifications` | Server decides when a visit or vaccine is due |
| Tooling | `uv` (Python packages), `ruff`, `mypy`, `pytest`; pnpm for the mobile app | Fast, modern workflow |
| Hosting | **Docker Compose on a VPS** (AWS EC2/Lightsail Mumbai, DigitalOcean Bangalore, or similar) | Same containers as development; keeps health data in India |

**Important trade-off:** with no local database, the app needs an internet connection to save a visit, open a household, hear an alert or ask a voice question. Keep voice notes small (about 15 seconds, compressed) so they upload even on weak 3G.

---

## 2. Architecture and Data Flow

```
 ASHA taps mic
      |
      v
 [Record 15-30 s audio, AAC 16 kHz mono]  --> saved in app cache
      |
      v
 [POST /v1/voice-notes  (multipart, client-generated UUID)]
      |   upload fails? -> audio stays in cache -> "Retry upload" button
      v
 FastAPI --> S3 (audio) --> Celery task chain
                              |
                              |-- 1. STT (Groq Whisper)  -> transcript (regional + English mix)
                              |-- 2. Extraction (Claude) -> structured JSON (Pydantic-validated)
                              |-- 3. Match/create beneficiary
                              |-- 4. Save visit + vitals + vaccines in PostgreSQL
                              |-- 5. Risk rule engine -> alerts
                              |-- 6. Schedule next-visit reminder (FCM)
                              v
 App polls GET /v1/voice-notes/{id} every ~1.5 s (or receives FCM push)
      --> status EXTRACTED: show review card + alerts
      --> expo-speech speaks the warning in the worker's language

 Voice question ("who has pending vaccines today?")
      --> POST /v1/voice-query (audio)
      --> STT --> intent classifier (rules + small LLM fallback)
      --> SQL on PostgreSQL --> short answer text
      --> app speaks the answer with expo-speech

 End of shift
      --> Summary generator --> PDF/JSON --> supervisor dashboard + PHC
```

**Key design rules**
1. **Server is the source of truth.** The app holds no records of its own, only a short-lived query cache.
2. **Keep payloads tiny.** Compressed mono audio, paginated lists, small JSON.
3. **Idempotent uploads.** The client generates the voice note UUID, so a retry never creates a duplicate.
4. **Human in the loop.** After extraction, show a one-tap confirmation card (large text, icons). Low-confidence fields are highlighted for correction.
5. **LLM extracts, rules decide.** Risk flags come from versioned clinical rules reviewed by a medical professional.

---

## 3. Repository Structure

```
sevavani/
├── README.md
├── STRUCTURE.md                      # this file
├── Makefile                          # shortcuts: make api, make worker, make mobile ...
├── .gitignore
├── .env.example
├── docker-compose.yml                # development: Postgres + Redis + MinIO
├── docker-compose.prod.yml           # production: + api, worker, caddy
├── Caddyfile
│
├── apps/
│   ├── mobile/                       # React Native (Expo dev build) Android app
│   │   ├── app.config.ts
│   │   ├── eas.json
│   │   ├── babel.config.js
│   │   ├── package.json
│   │   ├── tsconfig.json
│   │   ├── assets/
│   │   │   ├── icons/
│   │   │   ├── images/
│   │   │   └── sounds/               # alert chime, record start/stop beeps
│   │   └── src/
│   │       ├── app/                  # expo-router screens
│   │       │   ├── _layout.tsx
│   │       │   ├── index.tsx                 # Home: big mic button + today's visits
│   │       │   ├── login.tsx                 # phone OTP
│   │       │   ├── record.tsx                # recording UI, waveform, timer
│   │       │   ├── review/[noteId].tsx       # processing status + confirm extracted fields
│   │       │   ├── households/
│   │       │   │   ├── index.tsx             # household list by ward
│   │       │   │   └── [id].tsx              # household detail
│   │       │   ├── beneficiary/[id].tsx      # MCH card: ANC, BP trend, vaccines
│   │       │   ├── tasks.tsx                 # due visits, vaccines, follow-ups
│   │       │   ├── alerts.tsx                # high-risk alerts + referrals
│   │       │   ├── ask.tsx                   # voice Q&A
│   │       │   ├── summary.tsx               # end-of-shift summary
│   │       │   └── settings.tsx              # language, voice speed
│   │       ├── components/
│   │       │   ├── MicButton.tsx             # large, high-contrast, haptic
│   │       │   ├── AlertBanner.tsx
│   │       │   ├── ExtractedFieldCard.tsx
│   │       │   ├── BPChart.tsx
│   │       │   ├── NetworkBanner.tsx         # "No signal" message
│   │       │   └── ui/                       # Button, Text, Card, Icon
│   │       ├── features/
│   │       │   ├── recording/
│   │       │   │   ├── useRecorder.ts
│   │       │   │   └── uploadWithRetry.ts    # upload, keep file until confirmed
│   │       │   ├── voice-note/
│   │       │   │   └── useNoteStatus.ts      # polling hook for processing status
│   │       │   ├── alerts/
│   │       │   │   └── speakAlert.ts         # expo-speech in worker's language
│   │       │   ├── voice-qa/
│   │       │   │   └── useVoiceQuery.ts      # record -> /v1/voice-query -> speak answer
│   │       │   ├── summary/
│   │       │   │   └── useShiftSummary.ts
│   │       │   └── auth/
│   │       │       ├── useAuth.ts
│   │       │       └── tokenStore.ts         # expo-secure-store
│   │       ├── api/
│   │       │   ├── client.ts                 # axios instance + auth interceptor + timeouts
│   │       │   ├── generated/                # TS types generated from FastAPI OpenAPI
│   │       │   ├── queries/                  # TanStack Query hooks (households, tasks, alerts...)
│   │       │   └── endpoints.ts
│   │       ├── i18n/
│   │       │   ├── index.ts
│   │       │   └── locales/
│   │       │       ├── en.json
│   │       │       ├── hi.json
│   │       │       ├── te.json
│   │       │       ├── mr.json
│   │       │       └── ta.json
│   │       ├── store/                        # Zustand (UI state only: language, session)
│   │       ├── hooks/
│   │       ├── theme/
│   │       └── utils/
│   │
│   └── api/                          # Backend (Python / FastAPI)
│       ├── pyproject.toml            # dependencies (managed with uv)
│       ├── uv.lock
│       ├── Dockerfile
│       ├── alembic.ini
│       ├── alembic/
│       │   ├── env.py
│       │   └── versions/             # migration files
│       ├── scripts/
│       │   ├── seed.py               # demo worker, households, beneficiaries
│       │   └── export_openapi.py     # writes openapi.json for the mobile client
│       ├── app/
│       │   ├── main.py               # FastAPI app factory, routers, middleware
│       │   ├── core/
│       │   │   ├── config.py         # pydantic-settings (reads .env)
│       │   │   ├── security.py       # JWT, OTP hashing
│       │   │   ├── logging.py        # structlog setup
│       │   │   ├── errors.py
│       │   │   └── deps.py           # dependency injection: db session, current_worker
│       │   ├── db/
│       │   │   ├── base.py
│       │   │   ├── session.py        # async engine + sessionmaker
│       │   │   └── models/
│       │   │       ├── worker.py
│       │   │       ├── household.py
│       │   │       ├── beneficiary.py
│       │   │       ├── voice_note.py
│       │   │       ├── visit.py
│       │   │       ├── vaccination.py
│       │   │       ├── alert.py
│       │   │       ├── shift_summary.py
│       │   │       └── audit_log.py
│       │   ├── schemas/              # Pydantic request/response + extraction models
│       │   │   ├── auth.py
│       │   │   ├── beneficiary.py
│       │   │   ├── visit.py
│       │   │   ├── voice_note.py
│       │   │   ├── voice_query.py
│       │   │   ├── extraction.py     # ExtractedVisit (LLM output contract)
│       │   │   └── alert.py
│       │   ├── api/v1/               # routers
│       │   │   ├── auth.py           # OTP send/verify, refresh
│       │   │   ├── workers.py
│       │   │   ├── households.py
│       │   │   ├── beneficiaries.py
│       │   │   ├── visits.py
│       │   │   ├── vaccinations.py
│       │   │   ├── voice_notes.py    # upload + status + confirm
│       │   │   ├── voice_query.py    # spoken questions
│       │   │   ├── tasks.py
│       │   │   ├── alerts.py
│       │   │   ├── summaries.py
│       │   │   └── supervisor.py     # ANM / PHC dashboard APIs
│       │   ├── services/             # business logic (no HTTP code here)
│       │   │   ├── beneficiary_matcher.py   # fuzzy name + ward matching
│       │   │   ├── visit_service.py
│       │   │   ├── query_service.py         # intent -> SQL -> answer text
│       │   │   ├── reminder_service.py
│       │   │   └── summary_service.py       # builds shift summary + PDF
│       │   ├── clinical/
│       │   │   ├── rules.v1.json     # thresholds, versioned, clinician-reviewed
│       │   │   ├── rules_loader.py
│       │   │   └── evaluate.py       # pure function: vitals -> alerts
│       │   ├── pipeline/             # Celery background processing
│       │   │   ├── celery_app.py
│   │   │   ├── tasks.py          # transcribe -> extract -> match; risk runs after confirmation
│       │   │   └── providers/
│       │   │       ├── stt/
│       │   │       │   ├── base.py           # STTProvider interface
│       │   │       │   ├── groq.py           # Groq Whisper (free tier)
│       │   │       │   ├── local.py          # optional later: self-hosted faster-whisper
│       │   │       │   └── factory.py        # provider selection (STT_PROVIDER)
│       │   │       ├── llm/
│       │   │       │   ├── claude.py
│       │   │       │   └── prompts/
│       │   │       │       └── extract_visit.py
│       │   │       ├── tts/
│       │   │       ├── push/fcm.py
│       │   │       └── storage/s3.py
│       │   └── utils/                # number words, transliteration, dates
│       └── tests/
│           ├── test_rules.py         # golden cases for the clinical rules
│           ├── test_extraction.py
│           ├── test_voice_query.py
│           └── conftest.py
│
├── infra/
│   ├── terraform/                    # optional: S3 bucket + VPS provisioning
│   └── github-actions/
│
├── docs/
│   ├── architecture.md
│   ├── clinical-rules.md             # source of every threshold + reviewer sign-off
│   ├── privacy-and-consent.md
│   ├── prompt-design.md
│   └── test-voice-samples/           # sample audio + expected JSON per language
│
└── .github/workflows/
    ├── ci.yml                        # ruff + mypy + pytest + mobile typecheck/test
    └── mobile-build.yml              # EAS build
```

API types for the app: FastAPI generates `openapi.json`; run `openapi-typescript` to produce typed definitions in `apps/mobile/src/api/generated/`. The app and the server share no code, only this contract.

---

## 4. Database Design (PostgreSQL)

```sql
-- Workers and hierarchy
CREATE TABLE workers (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  phone TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  role TEXT CHECK (role IN ('ASHA','ANGANWADI','ANM','SUPERVISOR')) NOT NULL,
  language TEXT DEFAULT 'te',           -- te, hi, mr, ta, en
  phc_id UUID, village TEXT, district TEXT, state TEXT,
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE households (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  worker_id UUID REFERENCES workers(id),
  ward TEXT, head_of_household TEXT, address_note TEXT,
  lat DOUBLE PRECISION, lng DOUBLE PRECISION
);

CREATE TABLE beneficiaries (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  household_id UUID REFERENCES households(id),
  type TEXT CHECK (type IN ('PREGNANT_WOMAN','LACTATING_MOTHER','INFANT','CHILD')),
  name TEXT NOT NULL,
  dob DATE, lmp_date DATE, edd DATE,
  mother_id UUID REFERENCES beneficiaries(id),   -- for infants
  is_high_risk BOOLEAN DEFAULT false,
  consent_given_at TIMESTAMPTZ,                  -- DPDP consent
  updated_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE voice_notes (
  id UUID PRIMARY KEY,                           -- generated on the phone (idempotent retries)
  worker_id UUID REFERENCES workers(id),
  audio_url TEXT, duration_sec INT,
  language_detected TEXT,
  transcript TEXT,
  status TEXT CHECK (status IN ('UPLOADED','TRANSCRIBED','EXTRACTED','PENDING_REVIEW','CONFIRMED','FAILED')),
  extraction_json JSONB, confidence NUMERIC,
  recorded_at TIMESTAMPTZ, created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE visits (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  beneficiary_id UUID REFERENCES beneficiaries(id),
  worker_id UUID REFERENCES workers(id),
  voice_note_id UUID REFERENCES voice_notes(id),
  visit_date TIMESTAMPTZ NOT NULL,
  gestation_weeks INT,
  bp_systolic INT, bp_diastolic INT,
  hemoglobin NUMERIC, weight_kg NUMERIC, temperature_c NUMERIC,
  symptoms TEXT[], ifa_tablets_given INT,
  counselling TEXT[], notes TEXT,
  next_visit_date DATE,
  updated_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE vaccinations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  beneficiary_id UUID REFERENCES beneficiaries(id),
  vaccine TEXT NOT NULL,                         -- BCG, OPV0, Penta1, MR1, TT1 ...
  due_date DATE, given_date DATE,
  status TEXT CHECK (status IN ('DUE','GIVEN','MISSED')),
  updated_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE alerts (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  beneficiary_id UUID REFERENCES beneficiaries(id),
  visit_id UUID REFERENCES visits(id),
  severity TEXT CHECK (severity IN ('INFO','WARNING','URGENT')),
  rule_id TEXT, rule_version TEXT,
  message_key TEXT,                              -- maps to i18n string in the app
  referral_advised BOOLEAN DEFAULT false,
  acknowledged_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE device_tokens (                     -- FCM tokens for push reminders
  worker_id UUID REFERENCES workers(id),
  token TEXT PRIMARY KEY,
  updated_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE shift_summaries (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  worker_id UUID REFERENCES workers(id),
  summary_date DATE, totals JSONB, pdf_url TEXT,
  submitted_at TIMESTAMPTZ
);

CREATE TABLE audit_logs (
  id BIGSERIAL PRIMARY KEY,
  actor_id UUID, action TEXT, entity TEXT, entity_id UUID,
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX ON visits (beneficiary_id, visit_date DESC);
CREATE INDEX ON vaccinations (status, due_date);
CREATE INDEX ON alerts (beneficiary_id, created_at DESC);
CREATE INDEX ON households (worker_id);
```

PostgreSQL runs in the `postgres` Docker container (see section 10.2). In the Python project these tables are SQLAlchemy models in `app/db/models/`, created through Alembic migrations (`alembic revision --autogenerate`). The SQL above is the reference design.

---

## 5. Core API Endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/v1/auth/register` | Create worker account (email + password), returns JWT + refresh token |
| POST | `/v1/auth/login` | Email + password login, returns JWT + refresh token |
| POST | `/v1/auth/otp/send` | Send OTP to phone (legacy) |
| POST | `/v1/auth/otp/verify` | Verify OTP, return JWT + refresh token (legacy) |
| POST | `/v1/auth/refresh` | Rotate token |
| GET | `/v1/auth/me` | Current worker profile |
| POST | `/v1/devices` | Register FCM token |
| POST | `/v1/voice-notes` | Upload audio (multipart) with client-generated UUID (idempotent) |
| GET | `/v1/voice-notes` | List the logged-in worker's notes; filter with `?status=PENDING_REVIEW` |
| GET | `/v1/voice-notes/{id}` | Processing status, transcript, extraction, beneficiary match candidates |
| POST | `/v1/voice-notes/{id}/confirm` | Confirm with an existing beneficiary or an explicitly created beneficiary |
| POST | `/v1/voice-query` | Upload a spoken question, get answer text + data |
| GET | `/v1/households?ward=` | Households of the logged-in worker |
| GET | `/v1/beneficiaries/{id}` | MCH card: visits, BP trend, vaccines |
| GET | `/v1/tasks/today` | Due visits and vaccines |
| GET | `/v1/visits?date=today` | Confirmed visits completed today with beneficiary names |
| GET | `/v1/alerts?status=open` | Open high-risk alerts |
| POST | `/v1/alerts/{id}/ack` | Acknowledge alert / referral done |
| POST | `/v1/summaries` | Submit shift summary |
| GET | `/v1/supervisor/summaries?date=` | Supervisor view |

Interactive docs are available automatically at `/docs` (Swagger UI) and `/redoc`.

---

## 6. Extraction Contract (Pydantic, `app/schemas/extraction.py`)

The LLM must return **only** this shape. Anything invalid is rejected and sent to manual review.

```python
from pydantic import BaseModel, Field
from typing import Literal, Optional

class BP(BaseModel):
    systolic: int = Field(ge=50, le=300)
    diastolic: int = Field(ge=30, le=200)

class NextVisit(BaseModel):
    date: Optional[str] = None        # ISO date if explicit
    relative: Optional[str] = None    # e.g. "Friday", "after 3 days"

class ExtractedVisit(BaseModel):
    beneficiary_name: Optional[str] = None
    ward: Optional[str] = None
    beneficiary_type: Optional[Literal[
        "PREGNANT_WOMAN", "LACTATING_MOTHER", "INFANT", "CHILD"]] = None
    gestation_weeks: Optional[int] = Field(default=None, ge=1, le=42)
    bp: Optional[BP] = None
    hemoglobin: Optional[float] = None
    weight_kg: Optional[float] = None
    symptoms: list[str] = []
    ifa_tablets_given: Optional[int] = None
    vaccines_given: list[str] = []
    counselling: list[str] = []
    next_visit: Optional[NextVisit] = None
    field_confidence: dict[str, float] = {}
```

**Example**
Input speech: *"Ward 4 Lakshmi garu, seventh month pregnancy, BP 140 by 90, feeling dizzy, iron tablets given, next checkup Friday."*

Output: name = Lakshmi, ward = 4, gestation about 28 to 31 weeks, bp = 140/90, symptoms = [dizziness], IFA given (count unspecified), next_visit.relative = "Friday".

Prompt rules: never invent values, return `null` when unsure, convert spoken number words, keep names in original script plus transliteration. Use Claude tool use with this schema's JSON (`ExtractedVisit.model_json_schema()`) so output is constrained, then validate with `ExtractedVisit.model_validate(...)`.

---

## 6A. Speech-to-Text with Groq (free tier)

Groq hosts OpenAI's Whisper models behind an OpenAI-compatible endpoint: `https://api.groq.com/openai/v1/audio/transcriptions`.

**Setup**
1. Create a free account at console.groq.com and generate an API key.
2. Put it in `.env` as `GROQ_API_KEY` (server only, never in the app).
3. Set `STT_PROVIDER=groq` and `GROQ_STT_MODEL=whisper-large-v3`.

**Free-tier limits (at time of writing, verify at console.groq.com/docs/rate-limits)**

| Limit | Value |
|---|---|
| Requests per minute | 20 |
| Requests per day | 2,000 |
| Audio seconds per hour | 7,200 |
| Audio seconds per day | 28,800 |
| Max file size | 25 MB |
| SLA | None on the free tier |

With 15-second notes the **request limits bind first**: about 2,000 notes per day (roughly 100 workers at 20 notes each) and 20 per minute. That is enough for a demo and a small pilot.

**Provider code (`app/pipeline/providers/stt/groq.py`)**

```python
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from app.core.config import settings
from .base import STTProvider, Transcript

GROQ_URL = "https://api.groq.com/openai/v1/audio/transcriptions"

# Biases Whisper toward the medical words workers actually say
MEDICAL_PROMPT = (
    "ASHA home visit note. BP, haemoglobin, iron folic acid tablets, IFA, TT injection, "
    "ANC checkup, Penta, BCG, OPV, MR vaccine, pregnancy, weeks, weight, dizziness."
)

class RateLimited(Exception):
    pass

class GroqSTT(STTProvider):
    @retry(
        stop=stop_after_attempt(4),
        wait=wait_exponential(min=2, max=30),
        retry=retry_if_exception_type((RateLimited, httpx.TransportError)),
    )
    async def transcribe(self, audio: bytes, filename: str, language: str | None = None) -> Transcript:
        data = {
            "model": settings.groq_stt_model,
            "response_format": "verbose_json",   # includes per-segment confidence signals
            "temperature": "0",
            "prompt": MEDICAL_PROMPT,
        }
        if language:                              # ISO code: te, hi, mr, ta, en
            data["language"] = language
        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post(
                GROQ_URL,
                headers={"Authorization": f"Bearer {settings.groq_api_key}"},
                data=data,
                files={"file": (filename, audio)},
            )
        if r.status_code == 429:
            raise RateLimited(r.headers.get("retry-after"))
        r.raise_for_status()
        j = r.json()
        return Transcript(text=j["text"], language=j.get("language"), segments=j.get("segments", []))
```

Celery tasks are synchronous, so call it with `asyncio.run(provider.transcribe(...))`; FastAPI routes can `await` it directly.

**Staying inside the free limits**
- Send all STT work (voice notes and voice questions) through one Celery queue named `stt`, and run a single worker for it with `rate_limit="15/m"` on the task. This keeps you under 20 requests per minute.
- Keep a Redis counter of requests and audio seconds per day. When you pass about 90% of the cap, return a friendly "busy, try again later" status instead of failing.
- On a 429 response, honour the `retry-after` header (the retry decorator above handles this).
- Always pass the worker's `language` (from their profile) to Whisper; auto-detection is less reliable for short clips.

**Quality notes**
- Whisper is strongest in Hindi and weaker in Telugu, Marathi and Tamil. Test with 20 to 30 real recordings per language before you rely on it.
- `whisper-large-v3` is the more accurate model. `whisper-large-v3-turbo` is faster and cheaper if you move to a paid plan, with a small accuracy drop.
- Groq's guide says clips under 30 seconds are padded with silence and requests are billed with a minimum duration, so very short clips cost a little more than their length.
- Use `verbose_json` segment fields (`avg_logprob`, `no_speech_prob`) to detect bad audio. If the average confidence is low or speech probability is poor, show the "too noisy, please repeat" prompt. Tune the thresholds on your own recordings.
- If accuracy in Telugu is not good enough, switch `STT_PROVIDER=local` and self-host `faster-whisper` with an IIT Madras Telugu fine-tune (`vasista22/whisper-telugu-medium`). The provider interface means no other code changes.

**Privacy warning:** on the free tier your audio is sent to Groq's servers, which are outside India. Use only your own recorded test voices and consented demo data on the free tier. Do not send real patient audio until you have reviewed Groq's data terms or moved to a self-hosted or India-hosted option, and your DPDP consent flow covers it.

---

## 7. Clinical Rules (starting point, must be reviewed by a doctor / follow MoHFW guidelines)

`apps/api/app/clinical/rules.v1.json` (illustrative):

| Rule ID | Condition | Severity | Action |
|---|---|---|---|
| `BP_HIGH` | systolic >= 140 or diastolic >= 90 in pregnancy | WARNING | Advise recheck + PHC visit |
| `BP_SEVERE` | systolic >= 160 or diastolic >= 110 | URGENT | Immediate referral |
| `BP_HIGH_SYMPTOMS` | BP_HIGH plus headache / blurred vision / swelling / dizziness | URGENT | Immediate referral |
| `HB_SEVERE` | Hb < 7 g/dL | URGENT | Referral |
| `HB_ANAEMIA` | Hb 7 to 10.9 g/dL in pregnancy | WARNING | Ensure IFA, counsel, recheck |
| `ANC_MISSED` | ANC visit overdue > 7 days | WARNING | Reminder |
| `VACCINE_OVERDUE` | Infant vaccine past due date | WARNING | Task + alert |
| `DANGER_SIGNS` | bleeding, convulsions, reduced fetal movement, fever, etc. | URGENT | Immediate referral |

Every alert stores `rule_id` and `rule_version` for audit. The API returns a `message_key` (not free text); the app maps it to a translated sentence in `i18n/locales/*.json` and speaks it with `expo-speech`. Document sources and the clinical reviewer in `docs/clinical-rules.md`.

**Golden test cases**

```python
# tests/test_rules.py
import pytest
from app.clinical.evaluate import evaluate

CASES = [
    ({"type": "PREGNANT_WOMAN", "bp": (140, 90), "symptoms": []}, ["BP_HIGH"]),
    ({"type": "PREGNANT_WOMAN", "bp": (140, 90), "symptoms": ["dizziness"]}, ["BP_HIGH", "BP_HIGH_SYMPTOMS"]),
    ({"type": "PREGNANT_WOMAN", "bp": (165, 112), "symptoms": []}, ["BP_HIGH", "BP_SEVERE"]),
    ({"type": "PREGNANT_WOMAN", "hemoglobin": 6.5}, ["HB_SEVERE"]),
]

@pytest.mark.parametrize("vitals,expected", CASES)
def test_rules(vitals, expected):
    assert sorted(a.rule_id for a in evaluate(vitals)) == sorted(expected)
```

Adjust the expected lists to match the rules your doctor signs off.

---

## 8. Dependencies

### 8.1 Mobile (`apps/mobile`)

```bash
# Core
npx create-expo-app@latest apps/mobile --template blank-typescript
cd apps/mobile
npx expo install expo-dev-client expo-router expo-constants expo-linking expo-status-bar \
  react-native-safe-area-context react-native-screens react-native-gesture-handler \
  react-native-reanimated

# Audio / voice
npx expo install expo-audio expo-speech expo-haptics expo-keep-awake

# Files, security, notifications, build config
npx expo install expo-file-system expo-secure-store expo-notifications expo-localization \
  expo-build-properties

# Networking and data fetching
pnpm add axios @tanstack/react-query zustand zod date-fns uuid

# i18n
pnpm add i18next react-i18next

# UI
pnpm add react-native-svg victory-native @shopify/react-native-skia
pnpm add @expo/vector-icons

# Dev
pnpm add -D typescript @types/react jest jest-expo @testing-library/react-native eslint prettier openapi-typescript
```

### 8.2 Backend (`apps/api`, Python 3.12, managed with `uv`)

```bash
# install uv once:  pip install uv   (or see docs.astral.sh/uv)
cd apps/api
uv init --python 3.12
uv add fastapi "uvicorn[standard]" gunicorn
uv add "sqlalchemy[asyncio]" asyncpg alembic
uv add pydantic pydantic-settings email-validator
uv add celery redis
uv add boto3                              # S3 / MinIO
uv add anthropic                          # Claude API
uv add httpx                              # Groq REST calls, async HTTP
uv add firebase-admin                     # FCM push
uv add pyjwt python-multipart             # JWT + file uploads
uv add structlog tenacity                 # logging + retries
uv add reportlab                          # shift summary PDF
uv add rapidfuzz                          # fuzzy beneficiary name matching
uv add --dev pytest pytest-asyncio httpx pytest-cov ruff mypy
```

Resulting `pyproject.toml` (abridged)

```toml
[project]
name = "sevavani-api"
requires-python = ">=3.12"
dependencies = [
  "fastapi", "uvicorn[standard]", "gunicorn",
  "sqlalchemy[asyncio]", "asyncpg", "alembic",
  "pydantic", "pydantic-settings",
  "celery", "redis", "boto3", "anthropic", "httpx",
  "firebase-admin",
  "pyjwt", "python-multipart", "structlog", "tenacity",
  "reportlab", "rapidfuzz",
]

[tool.ruff]
line-length = 100

[tool.pytest.ini_options]
asyncio_mode = "auto"
```

### 8.3 External services and keys

| Service | Used for | Env var |
|---|---|---|
| Groq | Speech-to-text (Whisper), free tier. Key from console.groq.com | `GROQ_API_KEY` |
| Anthropic | Structured extraction | `ANTHROPIC_API_KEY` |
| Firebase | Push notifications (FCM) | `FIREBASE_SERVICE_ACCOUNT` |
| OTP / SMS provider (MSG91, Twilio) | Login OTP | `SMS_API_KEY` |
| AWS S3 / MinIO | Audio storage | `S3_BUCKET`, `S3_REGION`, `S3_ACCESS_KEY`, `S3_SECRET_KEY` |

---

## 9. Environment Files

`.env.example`

```bash
# API
APP_ENV=development
PORT=8000
# host 'localhost' when API runs on your laptop; use 'postgres' when the API runs inside Docker Compose
DATABASE_URL=postgresql+asyncpg://sevavani:sevavani@localhost:5432/sevavani
REDIS_URL=redis://localhost:6379/0
JWT_SECRET=change-me
JWT_REFRESH_SECRET=change-me-too

# Storage
S3_ENDPOINT=http://localhost:9000
S3_BUCKET=sevavani-audio
S3_REGION=ap-south-1
S3_ACCESS_KEY=minioadmin
S3_SECRET_KEY=minioadmin

# AI providers
GROQ_API_KEY=
GROQ_STT_MODEL=whisper-large-v3   # or whisper-large-v3-turbo (faster, slightly less accurate)
ANTHROPIC_API_KEY=
STT_PROVIDER=groq              # groq | local (later)
LLM_MODEL=claude-sonnet-4-6    # check the Anthropic docs for the latest model string

# Messaging
SMS_API_KEY=
FIREBASE_SERVICE_ACCOUNT=

# Mobile (apps/mobile/.env)
EXPO_PUBLIC_API_URL=http://10.0.2.2:8000    # Android emulator -> host machine
```

Never put AI provider keys in the mobile app. The app talks only to your API.

---

## 10. How to Build and Run

### 10.1 Prerequisites
- Python 3.12+, `uv`
- Node.js 20+, pnpm 9+ (`npm i -g pnpm`) for the mobile app
- Docker Desktop (runs PostgreSQL, Redis and MinIO; **no local Postgres install needed**)
- Android Studio (SDK 34+, an emulator or a physical phone with USB debugging)
- JDK 17
- Expo account (free) for EAS cloud builds: `npm i -g eas-cli`

### 10.2 One-time setup

```bash
git clone <your-repo> sevavani && cd sevavani
cp .env.example .env

# start infra
docker compose up -d            # postgres, redis, minio

# backend deps + database
cd apps/api
uv sync
uv run alembic revision --autogenerate -m "init"
uv run alembic upgrade head
uv run python scripts/seed.py   # demo worker, households, beneficiaries
cd ../..

# mobile deps
cd apps/mobile && pnpm install && cd ../..
```

`docker-compose.yml` (development)

```yaml
services:
  postgres:
    image: postgres:16
    container_name: sevavani-postgres
    restart: unless-stopped
    environment:
      POSTGRES_USER: sevavani
      POSTGRES_PASSWORD: sevavani
      POSTGRES_DB: sevavani
      TZ: Asia/Kolkata
    ports: ["5432:5432"]
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U sevavani -d sevavani"]
      interval: 5s
      timeout: 3s
      retries: 10
  redis:
    image: redis:7
    restart: unless-stopped
    ports: ["6379:6379"]
  minio:
    image: minio/minio
    restart: unless-stopped
    command: server /data --console-address ":9001"
    ports: ["9000:9000", "9001:9001"]
    volumes: [miniodata:/data]
volumes: { pgdata: {}, miniodata: {} }
```

#### PostgreSQL in Docker: everyday commands

```bash
docker compose up -d postgres                       # start only the database
docker compose ps                                   # check health status
docker compose logs -f postgres                     # view logs
docker compose exec postgres psql -U sevavani -d sevavani      # open SQL shell
docker compose exec postgres psql -U sevavani -d sevavani -c "\dt"   # list tables

# backup and restore
docker compose exec -T postgres pg_dump -U sevavani sevavani > backup_$(date +%F).sql
docker compose exec -T postgres psql -U sevavani -d sevavani < backup_2026-11-29.sql

# reset everything (DELETES ALL DATA)
docker compose down -v
```

Connection strings (the host name depends on where the API runs):

| API runs... | `DATABASE_URL` |
|---|---|
| On your laptop (uvicorn) | `postgresql+asyncpg://sevavani:sevavani@localhost:5432/sevavani` |
| Inside Docker Compose | `postgresql+asyncpg://sevavani:sevavani@postgres:5432/sevavani` |

Notes:
- Data survives restarts because of the `pgdata` volume. `docker compose down` keeps it; `docker compose down -v` deletes it.
- Optional GUI: add `dpage/pgadmin4` as another service, or connect with DBeaver / TablePlus to `localhost:5432`.
- Do not run a second Postgres on the host using port 5432, or change the mapping to `"5433:5432"`.

### 10.3 Run the backend

```bash
cd apps/api
uv run uvicorn app.main:app --reload --port 8000 --host 0.0.0.0   # API -> http://localhost:8000/docs
uv run celery -A app.pipeline.celery_app worker -l info            # pipeline worker (separate terminal)
```

Generate the typed mobile client whenever the API changes:

```bash
cd apps/api && uv run python scripts/export_openapi.py > openapi.json
cd ../mobile && npx openapi-typescript ../api/openapi.json -o src/api/generated/schema.ts
```

### 10.4 Run the Android app (development build)

Voice recording needs native code, so use a **development build**, not Expo Go.

```bash
cd apps/mobile
npx expo prebuild --platform android      # generates /android
npx expo run:android                      # builds and installs on emulator/device
npx expo start --dev-client               # start Metro
```

Tip: on a physical phone, replace `EXPO_PUBLIC_API_URL` with your laptop's LAN IP (e.g. `http://192.168.1.20:8000`) or use `ngrok`.

Android blocks plain `http://` traffic in release builds. For development only, allow it in `app.config.ts`, and remove it once you use HTTPS in production:

```ts
plugins: [
  ["expo-build-properties", { android: { usesCleartextTraffic: true } }]
]
```

### 10.5 Build a shareable APK (for pilot testing)

```bash
cd apps/mobile
eas login
eas build:configure
eas build --platform android --profile preview     # outputs .apk
```

`eas.json`

```json
{
  "build": {
    "development": { "developmentClient": true, "distribution": "internal" },
    "preview": { "distribution": "internal", "android": { "buildType": "apk" } },
    "production": { "android": { "buildType": "app-bundle" } }
  }
}
```

Local APK without EAS:

```bash
cd apps/mobile/android && ./gradlew assembleRelease
# output: android/app/build/outputs/apk/release/app-release.apk
```

### 10.6 Tests and quality checks

```bash
cd apps/api
uv run pytest                  # API, pipeline, rules, voice queries
uv run ruff check .            # lint
uv run mypy app                # type check

cd ../mobile
pnpm test                      # components, hooks
pnpm tsc --noEmit
```

### 10.7 Deploy the backend (Docker Compose on a VPS)

`apps/api/Dockerfile`

```dockerfile
FROM python:3.12-slim
WORKDIR /srv
RUN pip install uv
COPY apps/api/pyproject.toml apps/api/uv.lock ./
RUN uv sync --frozen --no-dev
COPY apps/api/ ./
ENV PATH="/srv/.venv/bin:$PATH"
CMD ["gunicorn", "app.main:app", "-k", "uvicorn.workers.UvicornWorker", "-w", "4", "-b", "0.0.0.0:8000"]
```

`docker-compose.prod.yml`

```yaml
services:
  postgres:
    image: postgres:16
    restart: always
    env_file: .env.prod
    environment:
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}
    volumes: [pgdata:/var/lib/postgresql/data]     # no public port: only reachable inside Docker
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER} -d ${POSTGRES_DB}"]
      interval: 10s
      retries: 10
  redis:
    image: redis:7
    restart: always
    volumes: [redisdata:/data]
  api:
    build: { context: ., dockerfile: apps/api/Dockerfile }
    restart: always
    env_file: .env.prod
    depends_on: { postgres: { condition: service_healthy }, redis: { condition: service_started } }
    expose: ["8000"]
  worker:
    build: { context: ., dockerfile: apps/api/Dockerfile }
    restart: always
    command: celery -A app.pipeline.celery_app worker -l info
    env_file: .env.prod
    depends_on: { postgres: { condition: service_healthy }, redis: { condition: service_started } }
  caddy:                                           # automatic HTTPS
    image: caddy:2
    restart: always
    ports: ["80:80", "443:443"]
    volumes: ["./Caddyfile:/etc/caddy/Caddyfile", "caddydata:/data"]
    depends_on: [api]
volumes: { pgdata: {}, redisdata: {}, caddydata: {} }
```

`Caddyfile`

```
api.yourdomain.com {
    reverse_proxy api:8000
}
```

Deploy steps:
1. Create a VPS in an Indian region (Ubuntu 22.04/24.04, 2 vCPU / 4 GB RAM is enough for a pilot) and install Docker.
2. Point `api.yourdomain.com` to the server's IP.
3. Copy the repo and create `.env.prod` with strong passwords and `DATABASE_URL=postgresql+asyncpg://USER:PASS@postgres:5432/DB`.
4. `docker compose -f docker-compose.prod.yml up -d --build`
5. Run migrations: `docker compose -f docker-compose.prod.yml exec api alembic upgrade head`
6. Set `EXPO_PUBLIC_API_URL=https://api.yourdomain.com`, remove `usesCleartextTraffic`, and rebuild the APK.

Production database care:
- Never expose port 5432 to the internet (the production file publishes no Postgres port).
- Daily backup cron on the server, copied off the machine (e.g. to S3 Mumbai):
  `0 2 * * * docker compose -f /opt/sevavani/docker-compose.prod.yml exec -T postgres pg_dump -U $POSTGRES_USER $POSTGRES_DB | gzip > /backups/sevavani_$(date +\%F).sql.gz`
- Enable disk encryption on the VPS volume and restrict SSH access (key only, firewall allowing 22/80/443).
- Test a restore at least once before the pilot.

---

## 11. Android Permissions (`app.config.ts`)

```ts
android: {
  package: "org.sevavani.app",
  permissions: [
    "RECORD_AUDIO",
    "POST_NOTIFICATIONS",
    "VIBRATE"
  ]
}
```
Request mic permission with a short, translated explanation on first use. (`INTERNET` is added automatically.)

---

## 12. UX Rules for Field Use
- One huge mic button on the home screen (min 96dp), high contrast for sunlight, haptic feedback on start/stop.
- Spoken prompts and confirmations in the worker's language; icons over text.
- Max recording length 30 to 60 seconds; auto-stop on silence.
- Record AAC at 16 kHz mono (about 15 KB per second or less) so a 15-second note uploads fast on weak networks.
- Upload with a timeout and automatic retries (3 attempts with backoff). If it still fails, keep the file in cache and show a big "Retry upload" button plus a "No signal" banner.
- While processing, show a clear progress state ("Listening... Understanding... Done") by polling the note status.
- Review card shows each extracted field with a confidence colour (green, amber, red); one tap to accept all.
- Urgent alerts: full-screen red card + chime + spoken message, repeats until acknowledged.
- Show a "too noisy, please repeat" prompt if STT confidence is low.
- Low-end phone support: target 2 GB RAM devices, keep APK under about 40 MB.

---

## 13. Security, Privacy and Compliance
- **Consent** recorded per beneficiary before storing identifiable data (India DPDP Act, 2023).
- Data in transit: HTTPS/TLS only in production. At rest: encrypted VPS disk for the Postgres Docker volume, regular off-server backups, S3 SSE. The phone stores only the login token (`expo-secure-store`) and temporary audio until upload.
- Delete the cached audio from the phone as soon as the server confirms the upload.
- Audio retention policy on the server: auto-delete raw audio after transcript confirmation (e.g. 30 days), configurable (Celery beat scheduled task).
- Third-party STT: audio sent to Groq leaves India. Free tier is for demo/test audio only; see section 6A.
- Role-based access: ASHA sees only her households; ANM/supervisor sees their catchment. Enforce in FastAPI dependencies and optionally Postgres row-level security.
- Audit log for every read/write of health records.
- Keep all data in Indian regions. Check with your state health department regarding NHM / ABDM data-integration requirements before real deployment.
- Disclaimer: SevaVani assists workers; it does not diagnose. Referral decisions remain with the worker and clinicians.

---

## 14. Build Roadmap

| Phase | Scope | Output |
|---|---|---|
| **1. MVP (1 to 2 weeks)** | Login, big mic, record, upload, STT via Groq Whisper (Telugu + Hindi), extraction, review card, save to PostgreSQL | Working demo of "speak, get structured card" |
| **2. Safety** | Rule engine (BP, Hb, danger signs), alerts API, spoken alert via `expo-speech`, alerts screen | Spoken warnings right after each visit |
| **3. Reliability** | Upload retry, status polling, low-bandwidth tuning, FCM push | Works on weak 3G |
| **4. Voice Q&A + reminders** | `/v1/voice-query` intent engine, pending vaccine queries, scheduled reminders | Hands-free queries |
| **5. Summaries** | End-of-shift summary, PDF, supervisor dashboard (web, optional) | Replaces night-time paperwork |
| **6. Pilot** | Add Marathi + Tamil, clinician review of rules, field testing with 5 to 10 workers, WER measurement | Pilot-ready build |

**Hackathon shortcut:** skip the supervisor dashboard, mock OTP login, and call Groq and Claude directly from a Celery task. Spend the time on a polished record, review and spoken-alert demo.

---

## 15. Root Shortcuts (`Makefile`)

```make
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
```

---

## 16. Success Metrics to Track
- Time saved per worker per day (target: 2 to 3 hours to under 30 minutes)
- Speech-to-field accuracy per language (word error rate and field-level F1)
- Percentage of voice notes confirmed without edits
- Time from tapping the mic to the review card appearing
- Upload success rate and retry count on weak networks
- High-risk cases detected and referred, vs. baseline
