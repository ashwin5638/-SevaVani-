from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import List, Optional
import uuid
from datetime import date
from app.core.deps import get_db, get_current_worker
from app.db.models.vaccination import Vaccination, VaccinationStatus
from app.db.models.beneficiary import Beneficiary
from app.db.models.household import Household
from app.db.models.worker import Worker
from app.schemas.vaccination import VaccinationCreate, VaccinationUpdate, VaccinationResponse

router = APIRouter(prefix="/vaccinations", tags=["vaccinations"])


@router.get("", response_model=List[VaccinationResponse])
async def list_vaccinations(
    beneficiary_id: Optional[uuid.UUID] = Query(None),
    status: Optional[VaccinationStatus] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    query = select(Vaccination).join(Beneficiary).join(Household).where(Household.worker_id == current_worker.id)
    if beneficiary_id:
        query = query.where(Vaccination.beneficiary_id == beneficiary_id)
    if status:
        query = query.where(Vaccination.status == status)

    result = await db.execute(query)
    vaccinations = result.scalars().all()
    return [VaccinationResponse.model_validate(v) for v in vaccinations]


@router.post("", response_model=VaccinationResponse, status_code=201)
async def create_vaccination(
    data: VaccinationCreate,
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    result = await db.execute(
        select(Beneficiary).join(Household).where(Beneficiary.id == data.beneficiary_id, Household.worker_id == current_worker.id)
    )
    beneficiary = result.scalar_one_or_none()
    if not beneficiary:
        raise HTTPException(status_code=404, detail="Beneficiary not found or not authorized")

    vaccination = Vaccination(**data.model_dump())
    db.add(vaccination)
    await db.flush()
    await db.refresh(vaccination)
    return VaccinationResponse.model_validate(vaccination)


@router.patch("/{vaccination_id}", response_model=VaccinationResponse)
async def update_vaccination(
    vaccination_id: uuid.UUID,
    data: VaccinationUpdate,
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    result = await db.execute(
        select(Vaccination).join(Beneficiary).join(Household).where(Vaccination.id == vaccination_id, Household.worker_id == current_worker.id)
    )
    vaccination = result.scalar_one_or_none()
    if not vaccination:
        raise HTTPException(status_code=404, detail="Vaccination not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(vaccination, field, value)

    await db.flush()
    await db.refresh(vaccination)
    return VaccinationResponse.model_validate(vaccination)