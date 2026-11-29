from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, date
import uuid


class VisitBase(BaseModel):
    beneficiary_id: uuid.UUID
    voice_note_id: Optional[uuid.UUID] = None
    visit_date: datetime
    gestation_weeks: Optional[int] = Field(None, ge=1, le=42)
    bp_systolic: Optional[int] = Field(None, ge=50, le=300)
    bp_diastolic: Optional[int] = Field(None, ge=30, le=200)
    hemoglobin: Optional[float] = Field(None, ge=0, le=30)
    weight_kg: Optional[float] = Field(None, ge=0, le=200)
    temperature_c: Optional[float] = Field(None, ge=30, le=45)
    symptoms: List[str] = []
    ifa_tablets_given: Optional[int] = Field(None, ge=0)
    counselling: List[str] = []
    notes: Optional[str] = None
    next_visit_date: Optional[date] = None


class VisitCreate(VisitBase):
    pass


class VisitUpdate(BaseModel):
    gestation_weeks: Optional[int] = Field(None, ge=1, le=42)
    bp_systolic: Optional[int] = Field(None, ge=50, le=300)
    bp_diastolic: Optional[int] = Field(None, ge=30, le=200)
    hemoglobin: Optional[float] = Field(None, ge=0, le=30)
    weight_kg: Optional[float] = Field(None, ge=0, le=200)
    temperature_c: Optional[float] = Field(None, ge=30, le=45)
    symptoms: Optional[List[str]] = None
    ifa_tablets_given: Optional[int] = Field(None, ge=0)
    counselling: Optional[List[str]] = None
    notes: Optional[str] = None
    next_visit_date: Optional[date] = None


class VisitResponse(VisitBase):
    id: uuid.UUID
    worker_id: uuid.UUID
    updated_at: datetime

    class Config:
        from_attributes = True


class VisitListResponse(BaseModel):
    id: uuid.UUID
    beneficiary_id: uuid.UUID
    beneficiary_name: str
    visit_date: datetime
    gestation_weeks: Optional[int] = None
    bp_systolic: Optional[int] = None
    bp_diastolic: Optional[int] = None
    next_visit_date: Optional[date] = None

    class Config:
        from_attributes = True