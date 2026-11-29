from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from app.core.deps import get_db, get_current_worker
from app.db.models.worker import Worker
from app.db.models.audit_log import AuditLog

router = APIRouter(prefix="/devices", tags=["devices"])


class DeviceTokenRequest(BaseModel):
    token: str


@router.post("")
async def register_device_token(
    data: DeviceTokenRequest,
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    from app.db.models.worker import DeviceToken

    result = await db.execute(select(DeviceToken).where(DeviceToken.token == data.token))
    existing = result.scalar_one_or_none()

    if existing:
        if existing.worker_id != current_worker.id:
            existing.worker_id = current_worker.id
    else:
        device_token = DeviceToken(worker_id=current_worker.id, token=data.token)
        db.add(device_token)

    audit = AuditLog(
        actor_id=current_worker.id,
        action="device_token_registered",
        entity="device_token",
        entity_id=None,
    )
    db.add(audit)

    await db.flush()
    return {"message": "Device token registered"}


@router.delete("")
async def unregister_device_token(
    data: DeviceTokenRequest,
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    from app.db.models.worker import DeviceToken

    result = await db.execute(select(DeviceToken).where(DeviceToken.token == data.token, DeviceToken.worker_id == current_worker.id))
    token = result.scalar_one_or_none()
    if token:
        await db.delete(token)

    return {"message": "Device token unregistered"}