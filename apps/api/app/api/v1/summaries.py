from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from typing import List, Optional
import uuid
from datetime import date, datetime
from app.core.deps import get_db, get_current_worker
from app.db.models.shift_summary import ShiftSummary
from app.db.models.worker import Worker
from app.services.summary_service import generate_shift_summary

router = APIRouter(prefix="/summaries", tags=["summaries"])


@router.post("", response_model=dict)
async def submit_shift_summary(
    summary_date: date = Query(...),
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    summary = await generate_shift_summary(db, current_worker.id, summary_date)
    return summary


@router.get("", response_model=List[dict])
async def list_shift_summaries(
    start_date: Optional[date] = Query(None),
    end_date: Optional[date] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    query = select(ShiftSummary).where(ShiftSummary.worker_id == current_worker.id)
    if start_date:
        query = query.where(ShiftSummary.summary_date >= start_date)
    if end_date:
        query = query.where(ShiftSummary.summary_date <= end_date)
    query = query.order_by(ShiftSummary.summary_date.desc())

    result = await db.execute(query)
    summaries = result.scalars().all()

    return [
        {
            "id": str(s.id),
            "summary_date": s.summary_date.isoformat(),
            "totals": s.totals,
            "pdf_url": s.pdf_url,
            "submitted_at": s.submitted_at.isoformat() if s.submitted_at else None,
        }
        for s in summaries
    ]