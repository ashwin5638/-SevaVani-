from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from typing import List, Optional
import uuid
from datetime import date
from app.core.deps import get_db, get_current_worker
from app.db.models.shift_summary import ShiftSummary
from app.db.models.worker import Worker, WorkerRole
from app.db.models.household import Household
from app.db.models.beneficiary import Beneficiary
from app.db.models.visit import Visit
from app.db.models.vaccination import Vaccination, VaccinationStatus
from app.db.models.alert import Alert, AlertSeverity

router = APIRouter(prefix="/supervisor", tags=["supervisor"])


def require_supervisor(current_worker: Worker = Depends(get_current_worker)):
    if current_worker.role != WorkerRole.SUPERVISOR and current_worker.role != WorkerRole.ANM:
        raise HTTPException(status_code=403, detail="Supervisor or ANM access required")
    return current_worker


@router.get("/summaries", response_model=List[dict])
async def get_supervisor_summaries(
    summary_date: date = Query(...),
    phc_id: Optional[uuid.UUID] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(require_supervisor),
):
    query = (
        select(ShiftSummary)
        .options(selectinload(ShiftSummary.worker))
        .join(Worker)
        .where(ShiftSummary.summary_date == summary_date)
    )

    if phc_id:
        query = query.where(Worker.phc_id == phc_id)
    elif current_worker.role == WorkerRole.ANM:
        query = query.where(Worker.phc_id == current_worker.phc_id)

    result = await db.execute(query)
    summaries = result.scalars().all()

    return [
        {
            "id": str(s.id),
            "worker_id": str(s.worker_id),
            "worker_name": s.worker.name,
            "worker_phone": s.worker.phone,
            "totals": s.totals,
            "pdf_url": s.pdf_url,
            "submitted_at": s.submitted_at.isoformat() if s.submitted_at else None,
        }
        for s in summaries
    ]


@router.get("/dashboard", response_model=dict)
async def get_dashboard(
    phc_id: Optional[uuid.UUID] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(require_supervisor),
):
    worker_query = select(Worker).where(Worker.role.in_([WorkerRole.ASHA, WorkerRole.ANGANWADI]))
    if phc_id:
        worker_query = worker_query.where(Worker.phc_id == phc_id)
    elif current_worker.role == WorkerRole.ANM:
        worker_query = worker_query.where(Worker.phc_id == current_worker.phc_id)

    workers_result = await db.execute(worker_query)
    workers = workers_result.scalars().all()
    worker_ids = [w.id for w in workers]

    total_households = await db.scalar(
        select(func.count(Household.id)).where(Household.worker_id.in_(worker_ids))
    )

    total_beneficiaries = await db.scalar(
        select(func.count(Beneficiary.id)).join(Household).where(Household.worker_id.in_(worker_ids))
    )

    high_risk_count = await db.scalar(
        select(func.count(Beneficiary.id)).join(Household).where(
            Household.worker_id.in_(worker_ids), Beneficiary.is_high_risk == True
        )
    )

    due_vaccines = await db.scalar(
        select(func.count(Vaccination.id))
        .join(Beneficiary)
        .join(Household)
        .where(Household.worker_id.in_(worker_ids), Vaccination.status == VaccinationStatus.DUE)
    )

    urgent_alerts = await db.scalar(
        select(func.count(Alert.id))
        .join(Beneficiary)
        .join(Household)
        .where(Household.worker_id.in_(worker_ids), Alert.severity == AlertSeverity.URGENT, Alert.acknowledged_at == None)
    )

    return {
        "workers_count": len(workers),
        "households_count": total_households or 0,
        "beneficiaries_count": total_beneficiaries or 0,
        "high_risk_count": high_risk_count or 0,
        "due_vaccines_count": due_vaccines or 0,
        "urgent_alerts_count": urgent_alerts or 0,
    }