from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
import uuid


class VoiceNoteUploadInit(BaseModel):
    note_id: uuid.UUID
    worker_id: uuid.UUID
    duration_sec: int = Field(..., gt=0, le=180)
    language: Optional[str] = Field(None, pattern=r'^(te|hi|mr|ta|en)$')
    recorded_at: datetime


class VoiceNoteStatusResponse(BaseModel):
    id: uuid.UUID
    worker_id: uuid.UUID
    audio_url: Optional[str] = None
    duration_sec: Optional[int] = None
    language_detected: Optional[str] = None
    transcript: Optional[str] = None
    status: str
    extraction_json: Optional[Dict[str, Any]] = None
    confidence: Optional[float] = None
    recorded_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class VoiceNoteConfirmRequest(BaseModel):
    extraction_json: Dict[str, Any]
    confidence: Optional[float] = Field(None, ge=0, le=1)


class VoiceNoteListResponse(BaseModel):
    id: uuid.UUID
    status: str
    transcript: Optional[str] = None
    recorded_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True