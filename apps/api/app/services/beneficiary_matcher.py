from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
import uuid
from rapidfuzz import fuzz, process
from app.db.models.beneficiary import Beneficiary
from app.db.models.household import Household


async def find_matching_beneficiary(
    db: AsyncSession,
    worker_id: uuid.UUID,
    name: str | None,
    ward: str | None,
) -> Beneficiary | None:
    if not name:
        return None

    result = await db.execute(
        select(Beneficiary)
        .options(selectinload(Beneficiary.household))
        .join(Household)
        .where(Household.worker_id == worker_id)
    )
    beneficiaries = result.scalars().all()

    if not beneficiaries:
        return None

    if ward:
        candidates = [b for b in beneficiaries if b.household.ward and b.household.ward.lower() == ward.lower()]
        if candidates:
            beneficiaries = candidates

    names = [b.name for b in beneficiaries]
    match = process.extractOne(name, names, scorer=fuzz.WRatio, score_cutoff=85)

    if match:
        matched_name = match[0]
        for b in beneficiaries:
            if b.name == matched_name:
                return b

    return None