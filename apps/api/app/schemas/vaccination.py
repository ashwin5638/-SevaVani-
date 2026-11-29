from pydantic import BaseModel, Field
from typing import Optional
from datetime import date, datetime
import uuid


class VaccinationBase(BaseModel):
    beneficiary_id: uuid.UUID
    vaccine: str = Field(..., min_length=1, max_length=100)
    due_date: date
    given_date: Optional[date] = None
    status: str = Field(default="DUE", pattern=r'^(DUE|GIVEN|MISSED)$')


class VaccinationCreate(VaccinationBase):
    pass


class VaccinationUpdate(BaseModel):
    given_date: Optional[date] = None
    status: Optional[str] = Field(None, pattern=r'^(DUE|GIVEN|MISSED)$')


class VaccinationResponse(VaccinationBase):
    id: uuid.UUID
    updated_at: datetime

    class Config:
        from_attributes = True