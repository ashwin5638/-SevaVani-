from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import List, Optional
import uuid
from app.core.deps import get_db, get_current_worker
from app.db.models.alert import Alert, AlertSeverity
from app.db.models.beneficiary import Beneficiary
from app.db.models.household import Household
from app.db.models.worker import Worker
from app.schemas.alert import AlertResponse, AlertAcknowledgeRequest

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=List[AlertResponse])
async def list_alerts(
    status: Optional[str] = Query(None, pattern=r'^(open|acknowledged)$'),
    severity: Optional[AlertSeverity] = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    query = (
        select(Alert)
        .options(selectinload(Alert.beneficiary))
        .join(Beneficiary)
        .join(Household)
        .where(Household.worker_id == current_worker.id)
        .order_by(Alert.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    if status == "open":
        query = query.where(Alert.acknowledged_at == None)
    elif status == "acknowledged":
        query = query.where(Alert.acknowledged_at != None)

    if severity:
        query = query.where(Alert.severity == severity)

    result = await db.execute(query)
    alerts = result.scalars().all()
    return [AlertResponse.model_validate(a) for a in alerts]


@router.post("/{alert_id}/ack", response_model=AlertResponse)
async def acknowledge_alert(
    alert_id: uuid.UUID,
    data: AlertAcknowledgeRequest,
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    result = await db.execute(
        select(Alert)
        .join(Beneficiary)
        .join(Household)
        .where(Alert.id == alert_id, Household.worker_id == current_worker.id)
    )
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    if alert.acknowledged_at:
        raise HTTPException(status_code=400, detail="Alert already acknowledged")

    from datetime import datetime, timezone
    alert.acknowledged_at = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(alert)
    return AlertResponse.model_validate(alert)