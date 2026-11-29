from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
import uuid


class VoiceQueryRequest(BaseModel):
    note_id: uuid.UUID
    worker_id: uuid.UUID
    duration_sec: int = Field(..., gt=0, le=60)
    language: Optional[str] = Field(None, pattern=r'^(te|hi|mr|ta|en)$')


class VoiceQueryResponse(BaseModel):
    answer_text: str
    answer_data: Optional[Dict[str, Any]] = None
    intent: str
    confidence: float