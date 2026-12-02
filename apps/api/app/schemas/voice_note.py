from pydantic import BaseModel, Field
from pydantic import field_validator, model_validator
from typing import Optional, Dict, Any, Literal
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
    visit_reference: Optional[str] = None

    class Config:
        from_attributes = True


class CreateBeneficiaryForConfirmation(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    type: Literal["PREGNANT_WOMAN", "LACTATING_MOTHER", "INFANT", "CHILD"]
    household_id: uuid.UUID

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        name = value.strip()
        if not name:
            raise ValueError("Name must not be blank")
        return name


class VoiceNoteConfirmRequest(BaseModel):
    beneficiary_id: Optional[uuid.UUID] = None
    create_new_beneficiary: Optional[CreateBeneficiaryForConfirmation] = None
    extraction_json: Optional[Dict[str, Any]] = None
    confidence: Optional[float] = Field(None, ge=0, le=1)

    @model_validator(mode="after")
    def require_one_beneficiary_choice(self) -> "VoiceNoteConfirmRequest":
        if (self.beneficiary_id is None) == (self.create_new_beneficiary is None):
            raise ValueError("Select an existing beneficiary or provide a new beneficiary")
        return self


class VoiceNoteListResponse(BaseModel):
    id: uuid.UUID
    status: str
    transcript: Optional[str] = None
    recorded_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True