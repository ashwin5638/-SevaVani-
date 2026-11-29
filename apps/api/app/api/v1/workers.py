from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
import uuid
from app.core.deps import get_db, get_current_worker
from app.db.models.worker import Worker
from app.schemas.auth import WorkerResponse

router = APIRouter(prefix="/workers", tags=["workers"])


@router.get("", response_model=List[WorkerResponse])
async def list_workers(
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
    role: Optional[str] = Query(None),
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
):
    if current_worker.role.value != "SUPERVISOR":
        raise HTTPException(status_code=403, detail="Only supervisors can list workers")

    query = select(Worker)
    if role:
        query = query.where(Worker.role == role)
    query = query.limit(limit).offset(offset)

    result = await db.execute(query)
    workers = result.scalars().all()
    return [WorkerResponse.model_validate(w) for w in workers]


@router.get("/{worker_id}", response_model=WorkerResponse)
async def get_worker(
    worker_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    if current_worker.role.value != "SUPERVISOR" and current_worker.id != worker_id:
        raise HTTPException(status_code=403, detail="Not authorized")

    result = await db.execute(select(Worker).where(Worker.id == worker_id))
    worker = result.scalar_one_or_none()
    if not worker:
        raise HTTPException(status_code=404, detail="Worker not found")

    return WorkerResponse.model_validate(worker)