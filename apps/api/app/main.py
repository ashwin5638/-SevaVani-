from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError
import structlog
from app.core.config import settings
from app.core.logging import setup_logging, get_logger
from app.core.errors import (
    AppException,
    app_exception_handler,
    validation_exception_handler,
    request_validation_exception_handler,
    integrity_exception_handler,
    generic_exception_handler,
)
from app.db.session import engine
from app.db.base import Base
from app.api.v1 import auth, workers, households, beneficiaries, visits, vaccinations, voice_notes, voice_query, tasks, alerts, summaries, supervisor, devices

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    logger.info("application_startup", env=settings.app_env)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield

    logger.info("application_shutdown")
    await engine.dispose()


app = FastAPI(
    title="SevaVani API",
    description="Voice field assistant for ASHA / Anganwadi workers",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(AppException, app_exception_handler)
app.add_exception_handler(RequestValidationError, request_validation_exception_handler)
app.add_exception_handler(ValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

app.include_router(auth.router, prefix="/v1")
app.include_router(workers.router, prefix="/v1")
app.include_router(households.router, prefix="/v1")
app.include_router(beneficiaries.router, prefix="/v1")
app.include_router(visits.router, prefix="/v1")
app.include_router(vaccinations.router, prefix="/v1")
app.include_router(voice_notes.router, prefix="/v1")
app.include_router(voice_query.router, prefix="/v1")
app.include_router(tasks.router, prefix="/v1")
app.include_router(alerts.router, prefix="/v1")
app.include_router(summaries.router, prefix="/v1")
app.include_router(supervisor.router, prefix="/v1")
app.include_router(devices.router, prefix="/v1")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "sevavani-api"}