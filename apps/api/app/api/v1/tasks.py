from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from sqlalchemy.orm import selectinload
from typing import List, Optional
import uuid
from datetime import date, datetime, timedelta
from app.core.deps import get_db, get_current_worker
from app.db.models.visit import Visit
from app.db.models.vaccination import Vaccination, VaccinationStatus
from app.db.models.beneficiary import Beneficiary
from app.db.models.household import Household
from app.db.models.worker import Worker

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("/today", response_model=dict)
async def get_today_tasks(
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    today = date.today()
    week_later = today + timedelta(days=7)

    visits_result = await db.execute(
        select(Visit)
        .options(selectinload(Visit.beneficiary))
        .join(Beneficiary)
        .join(Household)
        .where(
            Household.worker_id == current_worker.id,
            Visit.next_visit_date != None,
            Visit.next_visit_date <= week_later,
        )
        .order_by(Visit.next_visit_date)
    )
    due_visits = visits_result.scalars().all()

    vaccinations_result = await db.execute(
        select(Vaccination)
        .options(selectinload(Vaccination.beneficiary))
        .join(Beneficiary)
        .join(Household)
        .where(
            Household.worker_id == current_worker.id,
            Vaccination.status == VaccinationStatus.DUE,
            Vaccination.due_date <= week_later,
        )
        .order_by(Vaccination.due_date)
    )
    due_vaccinations = vaccinations_result.scalars().all()

    return {
        "visits": [
            {
                "id": str(v.id),
                "beneficiary_id": str(v.beneficiary_id),
                "beneficiary_name": v.beneficiary.name,
                "next_visit_date": v.next_visit_date.isoformat() if v.next_visit_date else None,
                "days_until": (v.next_visit_date - today).days if v.next_visit_date else None,
            }
            for v in due_visits
        ],
        "vaccinations": [
            {
                "id": str(v.id),
                "beneficiary_id": str(v.beneficiary_id),
                "beneficiary_name": v.beneficiary.name,
                "vaccine": v.vaccine,
                "due_date": v.due_date.isoformat(),
                "days_overdue": (today - v.due_date).days if v.due_date < today else 0,
            }
            for v in due_vaccinations
        ],
    }