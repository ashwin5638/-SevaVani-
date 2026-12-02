from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, or_
from sqlalchemy.orm import selectinload
from typing import List, Optional
import uuid
from datetime import date, datetime, time, timedelta, timezone
from app.core.deps import get_db, get_current_worker
from app.db.models.visit import Visit
from app.db.models.beneficiary import Beneficiary
from app.db.models.household import Household
from app.db.models.worker import Worker
from app.db.models.voice_note import VoiceNote, VoiceNoteStatus
from app.schemas.visit import VisitCreate, VisitUpdate, VisitResponse, VisitListResponse

router = APIRouter(prefix="/visits", tags=["visits"])


@router.get("", response_model=List[VisitListResponse])
async def list_visits(
    beneficiary_id: Optional[uuid.UUID] = Query(None),
    visit_date: Optional[str] = Query(None, alias="date"),
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
) -> List[VisitListResponse]:
    query = (
        select(Visit)
        .options(selectinload(Visit.beneficiary))
        .join(Beneficiary)
        .join(Household)
        .outerjoin(VoiceNote, Visit.voice_note_id == VoiceNote.id)
        .where(
            Household.worker_id == current_worker.id,
            Visit.beneficiary_id.is_not(None),
        )
        .where(
            or_(
                Visit.voice_note_id.is_(None),
                VoiceNote.status == VoiceNoteStatus.CONFIRMED,
            )
        )
        .order_by(desc(Visit.visit_date))
        .limit(limit)
        .offset(offset)
    )
    if beneficiary_id:
        query = query.where(Visit.beneficiary_id == beneficiary_id)
    if visit_date:
        try:
            target_date = date.today() if visit_date == "today" else date.fromisoformat(visit_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Invalid visit date") from exc
        start = datetime.combine(target_date, time.min, tzinfo=timezone.utc)
        query = query.where(
            Visit.visit_date >= start,
            Visit.visit_date < start + timedelta(days=1),
        )

    result = await db.execute(query)
    visits = result.scalars().all()

    return [
        VisitListResponse(
            id=v.id,
            beneficiary_id=v.beneficiary_id,
            beneficiary_name=v.beneficiary.name,
            visit_date=v.visit_date,
            gestation_weeks=v.gestation_weeks,
            bp_systolic=v.bp_systolic,
            bp_diastolic=v.bp_diastolic,
            next_visit_date=v.next_visit_date,
        )
        for v in visits
    ]


@router.post("", response_model=VisitResponse, status_code=201)
async def create_visit(
    data: VisitCreate,
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
) -> VisitResponse:
    result = await db.execute(
        select(Beneficiary).join(Household).where(Beneficiary.id == data.beneficiary_id, Household.worker_id == current_worker.id)
    )
    beneficiary = result.scalar_one_or_none()
    if not beneficiary:
        raise HTTPException(status_code=404, detail="Beneficiary not found or not authorized")

    visit = Visit(**data.model_dump(), worker_id=current_worker.id)
    db.add(visit)
    await db.flush()
    await db.refresh(visit)
    return VisitResponse.model_validate(visit)


@router.get("/{visit_id}", response_model=VisitResponse)
async def get_visit(
    visit_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
) -> VisitResponse:
    result = await db.execute(
        select(Visit)
        .options(selectinload(Visit.voice_note), selectinload(Visit.beneficiary))
        .join(Beneficiary)
        .join(Household)
        .where(Visit.id == visit_id, Household.worker_id == current_worker.id)
    )
    visit = result.scalar_one_or_none()
    if not visit:
        raise HTTPException(status_code=404, detail="Visit not found")

    return VisitResponse.model_validate(visit)


@router.patch("/{visit_id}", response_model=VisitResponse)
async def update_visit(
    visit_id: uuid.UUID,
    data: VisitUpdate,
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
) -> VisitResponse:
    result = await db.execute(
        select(Visit).join(Beneficiary).join(Household).where(Visit.id == visit_id, Household.worker_id == current_worker.id)
    )
    visit = result.scalar_one_or_none()
    if not visit:
        raise HTTPException(status_code=404, detail="Visit not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(visit, field, value)

    await db.flush()
    await db.refresh(visit)
    return VisitResponse.model_validate(visit)