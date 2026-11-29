from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import Optional
import uuid
from datetime import datetime
from app.core.deps import get_db, get_current_worker
from app.db.models.voice_note import VoiceNote, VoiceNoteStatus
from app.db.models.worker import Worker
from app.schemas.voice_note import VoiceNoteUploadInit, VoiceNoteStatusResponse, VoiceNoteConfirmRequest, VoiceNoteListResponse
from app.pipeline.providers.storage.s3 import get_storage
from app.pipeline.tasks import process_voice_note_task
from app.core.config import settings

router = APIRouter(prefix="/voice-notes", tags=["voice-notes"])


@router.post("", response_model=VoiceNoteStatusResponse, status_code=201)
async def upload_voice_note(
    note_id: uuid.UUID = Form(...),
    duration_sec: int = Form(...),
    language: Optional[str] = Form(None),
    recorded_at: datetime = Form(...),
    audio: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    if duration_sec > 180:
        raise HTTPException(status_code=400, detail="Audio too long (max 180 seconds)")

    result = await db.execute(select(VoiceNote).where(VoiceNote.id == note_id))
    existing = result.scalar_one_or_none()
    if existing:
        if existing.worker_id != current_worker.id:
            raise HTTPException(status_code=403, detail="Note ID belongs to another worker")
        if existing.status != VoiceNoteStatus.UPLOADED:
            raise HTTPException(status_code=409, detail="Note already processed")
        voice_note = existing
    else:
        voice_note = VoiceNote(
            id=note_id,
            worker_id=current_worker.id,
            duration_sec=duration_sec,
            language_detected=language,
            recorded_at=recorded_at,
            status=VoiceNoteStatus.UPLOADED,
        )
        db.add(voice_note)

    storage = get_storage()
    key = f"audio/{current_worker.id}/{note_id}.m4a"
    audio_bytes = await audio.read()
    storage.put_object(Bucket=settings.s3_bucket, Key=key, Body=audio_bytes, ContentType="audio/mp4")
    
    # Generate appropriate URL based on storage backend
    if settings.effective_storage_backend == "local":
        voice_note.audio_url = f"file://{settings.local_storage_path}/{settings.s3_bucket}/{key}"
    else:
        voice_note.audio_url = f"{settings.s3_endpoint}/{settings.s3_bucket}/{key}"

    await db.flush()
    await db.refresh(voice_note)

    await db.commit()
    process_voice_note_task.delay(str(note_id))

    return VoiceNoteStatusResponse.model_validate(voice_note)


@router.get("/{note_id}", response_model=VoiceNoteStatusResponse)
async def get_voice_note_status(
    note_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    result = await db.execute(
        select(VoiceNote).where(VoiceNote.id == note_id, VoiceNote.worker_id == current_worker.id)
    )
    voice_note = result.scalar_one_or_none()
    if not voice_note:
        raise HTTPException(status_code=404, detail="Voice note not found")

    return VoiceNoteStatusResponse.model_validate(voice_note)


@router.post("/{note_id}/confirm", response_model=VoiceNoteStatusResponse)
async def confirm_voice_note(
    note_id: uuid.UUID,
    data: VoiceNoteConfirmRequest,
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    result = await db.execute(
        select(VoiceNote).where(VoiceNote.id == note_id, VoiceNote.worker_id == current_worker.id)
    )
    voice_note = result.scalar_one_or_none()
    if not voice_note:
        raise HTTPException(status_code=404, detail="Voice note not found")

    if voice_note.status != VoiceNoteStatus.EXTRACTED:
        raise HTTPException(status_code=400, detail="Note not ready for confirmation")

    voice_note.extraction_json = data.extraction_json
    voice_note.confidence = data.confidence
    voice_note.status = VoiceNoteStatus.CONFIRMED

    await db.flush()
    await db.refresh(voice_note)

    from app.services.visit_service import create_visit_from_extraction
    await create_visit_from_extraction(db, voice_note)

    return VoiceNoteStatusResponse.model_validate(voice_note)


@router.get("", response_model=list[VoiceNoteListResponse])
async def list_voice_notes(
    status: Optional[VoiceNoteStatus] = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    current_worker: Worker = Depends(get_current_worker),
):
    query = select(VoiceNote).where(VoiceNote.worker_id == current_worker.id).order_by(VoiceNote.created_at.desc()).limit(limit).offset(offset)
    if status:
        query = query.where(VoiceNote.status == status)

    result = await db.execute(query)
    notes = result.scalars().all()
    return [VoiceNoteListResponse.model_validate(n) for n in notes]