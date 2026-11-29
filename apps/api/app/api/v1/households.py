from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import List, Optional
import uuid
from app.core.deps import get_db, get_current_worker
from app.db.models.household import Household
from app.db.models.beneficiary import Beneficiary
from app.db.models.worker import Worker

router = APIRouter(prefix="/households", tags=["households"])


@router.get("", response_model=List[dict])
async def list_households(
    ward: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    query = select(Household).options(selectinload(Household.beneficiaries)).where(Household.worker_id == current_worker.id)
    if ward:
        query = query.where(Household.ward == ward)

    result = await db.execute(query)
    households = result.scalars().all()

    return [
        {
            "id": str(h.id),
            "ward": h.ward,
            "head_of_household": h.head_of_household,
            "address_note": h.address_note,
            "lat": h.lat,
            "lng": h.lng,
            "beneficiaries_count": len(h.beneficiaries),
        }
        for h in households
    ]


@router.get("/{household_id}", response_model=dict)
async def get_household(
    household_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    result = await db.execute(
        select(Household)
        .options(selectinload(Household.beneficiaries))
        .where(Household.id == household_id, Household.worker_id == current_worker.id)
    )
    household = result.scalar_one_or_none()
    if not household:
        raise HTTPException(status_code=404, detail="Household not found")

    return {
        "id": str(household.id),
        "ward": household.ward,
        "head_of_household": household.head_of_household,
        "address_note": household.address_note,
        "lat": household.lat,
        "lng": household.lng,
        "beneficiaries": [
            {
                "id": str(b.id),
                "type": b.type.value,
                "name": b.name,
                "dob": b.dob.isoformat() if b.dob else None,
                "is_high_risk": b.is_high_risk,
            }
            for b in household.beneficiaries
        ],
    }