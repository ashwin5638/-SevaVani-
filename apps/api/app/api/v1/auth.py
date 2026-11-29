from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select
import structlog
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_otp,
    hash_password,
    generate_otp,
    verify_otp,
    verify_password,
    decode_token,
)
from app.core.deps import get_db, get_current_worker
from app.db.models.worker import Worker, WorkerRole
from app.schemas.auth import (
    EmailPasswordLoginRequest,
    OTPSendRequest,
    OTPVerifyRequest,
    RegisterRequest,
    TokenResponse,
    RefreshRequest,
    WorkerResponse,
)
from app.core.errors import UnauthorizedError, ValidationError

router = APIRouter(prefix="/auth", tags=["auth"])
logger = structlog.get_logger(__name__)

OTP_STORE = {}  # In production, use Redis with TTL


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register_worker(request: RegisterRequest, db: AsyncSession = Depends(get_db)):
    email = request.email.strip().lower()

    existing = await db.execute(select(Worker).where(func.lower(Worker.email) == email))
    if existing.scalar_one_or_none():
        raise ValidationError("An account with this email already exists")

    if request.phone:
        existing_phone = await db.execute(select(Worker).where(Worker.phone == request.phone))
        if existing_phone.scalar_one_or_none():
            raise ValidationError("An account with this phone already exists")

    worker = Worker(
        name=request.name.strip(),
        email=email,
        hashed_password=hash_password(request.password),
        phone=request.phone,
        role=WorkerRole(request.role),
        language=request.language,
    )
    db.add(worker)
    await db.flush()

    access_token = create_access_token({"sub": str(worker.id), "email": email, "role": worker.role.value})
    refresh_token = create_refresh_token({"sub": str(worker.id)})

    await db.commit()

    logger.info("register_success", worker_id=str(worker.id))

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        worker=WorkerResponse.model_validate(worker),
    )


@router.post("/login", response_model=TokenResponse)
async def login_with_email_password(request: EmailPasswordLoginRequest, db: AsyncSession = Depends(get_db)):
    email = request.email.strip().lower()

    result = await db.execute(select(Worker).where(func.lower(Worker.email) == email))
    worker = result.scalar_one_or_none()

    if not worker or not worker.hashed_password or not verify_password(request.password, worker.hashed_password):
        logger.warning("login_failed", email=email)
        raise UnauthorizedError("Invalid email or password")

    access_token = create_access_token(
        {"sub": str(worker.id), "email": worker.email, "role": worker.role.value}
    )
    refresh_token = create_refresh_token({"sub": str(worker.id)})

    logger.info("login_success", worker_id=str(worker.id))

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        worker=WorkerResponse.model_validate(worker),
    )


@router.post("/otp/send")
async def send_otp(request: OTPSendRequest, db: AsyncSession = Depends(get_db)):
    logger.info("otp_send_requested", phone=request.phone)

    result = await db.execute(select(Worker).where(Worker.phone == request.phone))
    worker = result.scalar_one_or_none()

    if not worker:
        raise HTTPException(status_code=404, detail="Worker not registered")

    otp = generate_otp()
    OTP_STORE[request.phone] = hash_otp(otp)

    logger.info("otp_generated", phone=request.phone, otp=otp)  # Only for dev

    return {"message": "OTP sent", "dev_otp": otp if settings.app_env == "development" else None}


@router.post("/otp/verify", response_model=TokenResponse)
async def verify_otp_endpoint(request: OTPVerifyRequest, db: AsyncSession = Depends(get_db)):
    logger.info("otp_verify_attempt", phone=request.phone)

    stored_hash = OTP_STORE.get(request.phone)
    if not stored_hash or not verify_otp(request.otp, stored_hash):
        logger.warning("otp_invalid", phone=request.phone)
        raise UnauthorizedError("Invalid or expired OTP")

    del OTP_STORE[request.phone]

    result = await db.execute(select(Worker).where(Worker.phone == request.phone))
    worker = result.scalar_one_or_none()
    if not worker:
        raise HTTPException(status_code=404, detail="Worker not found")

    access_token = create_access_token(
        {"sub": str(worker.id), "phone": worker.phone, "email": worker.email, "role": worker.role.value}
    )
    refresh_token = create_refresh_token({"sub": str(worker.id)})

    logger.info("login_success", worker_id=str(worker.id))

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        worker=WorkerResponse.model_validate(worker),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(request: RefreshRequest, db: AsyncSession = Depends(get_db)):
    payload = decode_token(request.refresh_token, "refresh")
    if not payload:
        raise UnauthorizedError("Invalid refresh token")

    worker_id = payload.get("sub")
    result = await db.execute(select(Worker).where(Worker.id == worker_id))
    worker = result.scalar_one_or_none()
    if not worker:
        raise UnauthorizedError("Worker not found")

    access_token = create_access_token(
        {"sub": str(worker.id), "phone": worker.phone, "email": worker.email, "role": worker.role.value}
    )
    refresh_token = create_refresh_token({"sub": str(worker.id)})

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        worker=WorkerResponse.model_validate(worker),
    )


@router.get("/me", response_model=WorkerResponse)
async def get_current_worker_info(worker: Worker = Depends(get_current_worker)):
    return WorkerResponse.model_validate(worker)