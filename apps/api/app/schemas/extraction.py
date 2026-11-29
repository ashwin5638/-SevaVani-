from pydantic import BaseModel, Field
from typing import Optional, Literal, Dict, List


class BP(BaseModel):
    systolic: int = Field(ge=50, le=300)
    diastolic: int = Field(ge=30, le=200)


class NextVisit(BaseModel):
    date: Optional[str] = None
    relative: Optional[str] = None


class ExtractedVisit(BaseModel):
    beneficiary_name: Optional[str] = None
    ward: Optional[str] = None
    beneficiary_type: Optional[Literal["PREGNANT_WOMAN", "LACTATING_MOTHER", "INFANT", "CHILD"]] = None
    gestation_weeks: Optional[int] = Field(default=None, ge=1, le=42)
    bp: Optional[BP] = None
    hemoglobin: Optional[float] = None
    weight_kg: Optional[float] = None
    symptoms: List[str] = []
    ifa_tablets_given: Optional[int] = None
    vaccines_given: List[str] = []
    counselling: List[str] = []
    next_visit: Optional[NextVisit] = None
    field_confidence: Dict[str, float] = {}

    def to_visit_dict(self) -> Dict:
        result = {}
        if self.gestation_weeks is not None:
            result["gestation_weeks"] = self.gestation_weeks
        if self.bp is not None:
            result["bp_systolic"] = self.bp.systolic
            result["bp_diastolic"] = self.bp.diastolic
        if self.hemoglobin is not None:
            result["hemoglobin"] = self.hemoglobin
        if self.weight_kg is not None:
            result["weight_kg"] = self.weight_kg
        if self.symptoms:
            result["symptoms"] = self.symptoms
        if self.ifa_tablets_given is not None:
            result["ifa_tablets_given"] = self.ifa_tablets_given
        if self.vaccines_given:
            result["vaccines_given"] = self.vaccines_given
        if self.counselling:
            result["counselling"] = self.counselling
        if self.next_visit is not None:
            if self.next_visit.date:
                result["next_visit_date"] = self.next_visit.date
            elif self.next_visit.relative:
                result["next_visit_relative"] = self.next_visit.relative
        return result