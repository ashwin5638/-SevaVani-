from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
import uuid
from datetime import datetime
from app.core.deps import get_db, get_current_worker
from app.db.models.worker import Worker
from app.schemas.voice_query import VoiceQueryRequest, VoiceQueryResponse
from app.services.query_service import process_voice_query

router = APIRouter(prefix="/voice-query", tags=["voice-query"])


@router.post("", response_model=VoiceQueryResponse)
async def voice_query(
    note_id: uuid.UUID = Form(...),
    duration_sec: int = Form(...),
    language: Optional[str] = Form(None),
    audio: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    if duration_sec > 60:
        raise HTTPException(status_code=400, detail="Query too long (max 60 seconds)")

    audio_bytes = await audio.read()

    response = await process_voice_query(
        db=db,
        worker=current_worker,
        audio_bytes=audio_bytes,
        note_id=note_id,
        language=language,
    )

    return response