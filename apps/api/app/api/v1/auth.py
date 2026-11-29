from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import structlog
from app.core.config import settings
from app.core.security import create_access_token, create_refresh_token, hash_otp, generate_otp, verify_otp, decode_token
from app.core.deps import get_db, get_current_worker
from app.db.models.worker import Worker
from app.schemas.auth import OTPSendRequest, OTPVerifyRequest, TokenResponse, RefreshRequest, WorkerResponse
from app.core.errors import UnauthorizedError, ValidationError

router = APIRouter(prefix="/auth", tags=["auth"])
logger = structlog.get_logger(__name__)

OTP_STORE = {}  # In production, use Redis with TTL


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

    access_token = create_access_token({"sub": str(worker.id), "phone": worker.phone, "role": worker.role.value})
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

    access_token = create_access_token({"sub": str(worker.id), "phone": worker.phone, "role": worker.role.value})
    refresh_token = create_refresh_token({"sub": str(worker.id)})

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        worker=WorkerResponse.model_validate(worker),
    )


@router.get("/me", response_model=WorkerResponse)
async def get_current_worker_info(worker: Worker = Depends(get_current_worker)):
    return WorkerResponse.model_validate(worker)