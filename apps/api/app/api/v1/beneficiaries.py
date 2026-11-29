from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import List, Optional
import uuid
from app.core.deps import get_db, get_current_worker
from app.db.models.beneficiary import Beneficiary, BeneficiaryType
from app.db.models.household import Household
from app.db.models.visit import Visit
from app.db.models.vaccination import Vaccination
from app.db.models.worker import Worker
from app.schemas.beneficiary import BeneficiaryCreate, BeneficiaryUpdate, BeneficiaryResponse, BeneficiaryListResponse

router = APIRouter(prefix="/beneficiaries", tags=["beneficiaries"])


@router.get("", response_model=List[BeneficiaryListResponse])
async def list_beneficiaries(
    household_id: Optional[uuid.UUID] = Query(None),
    type: Optional[BeneficiaryType] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    query = select(Beneficiary).join(Household).where(Household.worker_id == current_worker.id)
    if household_id:
        query = query.where(Beneficiary.household_id == household_id)
    if type:
        query = query.where(Beneficiary.type == type)

    result = await db.execute(query)
    beneficiaries = result.scalars().all()
    return [BeneficiaryListResponse.model_validate(b) for b in beneficiaries]


@router.post("", response_model=BeneficiaryResponse, status_code=201)
async def create_beneficiary(
    data: BeneficiaryCreate,
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    result = await db.execute(select(Household).where(Household.id == data.household_id, Household.worker_id == current_worker.id))
    household = result.scalar_one_or_none()
    if not household:
        raise HTTPException(status_code=404, detail="Household not found or not authorized")

    beneficiary = Beneficiary(**data.model_dump())
    db.add(beneficiary)
    await db.flush()
    await db.refresh(beneficiary)
    return BeneficiaryResponse.model_validate(beneficiary)


@router.get("/{beneficiary_id}", response_model=BeneficiaryResponse)
async def get_beneficiary(
    beneficiary_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    result = await db.execute(
        select(Beneficiary)
        .options(
            selectinload(Beneficiary.visits).selectinload(Visit.voice_note),
            selectinload(Beneficiary.vaccinations),
        )
        .join(Household)
        .where(Beneficiary.id == beneficiary_id, Household.worker_id == current_worker.id)
    )
    beneficiary = result.scalar_one_or_none()
    if not beneficiary:
        raise HTTPException(status_code=404, detail="Beneficiary not found")

    return BeneficiaryResponse.model_validate(beneficiary)


@router.patch("/{beneficiary_id}", response_model=BeneficiaryResponse)
async def update_beneficiary(
    beneficiary_id: uuid.UUID,
    data: BeneficiaryUpdate,
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    result = await db.execute(
        select(Beneficiary).join(Household).where(Beneficiary.id == beneficiary_id, Household.worker_id == current_worker.id)
    )
    beneficiary = result.scalar_one_or_none()
    if not beneficiary:
        raise HTTPException(status_code=404, detail="Beneficiary not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(beneficiary, field, value)

    await db.flush()
    await db.refresh(beneficiary)
    return BeneficiaryResponse.model_validate(beneficiary)