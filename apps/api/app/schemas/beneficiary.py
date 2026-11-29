from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date, datetime
import uuid
from app.schemas.visit import VisitResponse
from app.schemas.vaccination import VaccinationResponse


class BeneficiaryBase(BaseModel):
    household_id: uuid.UUID
    type: str = Field(..., pattern=r'^(PREGNANT_WOMAN|LACTATING_MOTHER|INFANT|CHILD)$')
    name: str = Field(..., min_length=1, max_length=255)
    dob: Optional[date] = None
    lmp_date: Optional[date] = None
    edd: Optional[date] = None
    mother_id: Optional[uuid.UUID] = None


class BeneficiaryCreate(BeneficiaryBase):
    pass


class BeneficiaryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    dob: Optional[date] = None
    lmp_date: Optional[date] = None
    edd: Optional[date] = None
    mother_id: Optional[uuid.UUID] = None
    is_high_risk: Optional[bool] = None
    consent_given_at: Optional[datetime] = None


class BeneficiaryResponse(BeneficiaryBase):
    id: uuid.UUID
    is_high_risk: bool
    consent_given_at: Optional[datetime] = None
    updated_at: datetime
    visits: List[VisitResponse] = []
    vaccinations: List[VaccinationResponse] = []

    class Config:
        from_attributes = True


class BeneficiaryListResponse(BaseModel):
    id: uuid.UUID
    household_id: uuid.UUID
    type: str
    name: str
    dob: Optional[date] = None
    is_high_risk: bool
    updated_at: datetime

    class Config:
        from_attributes = True