import re
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field, ValidationInfo, model_validator


# IFA/iron tablets are commonly given in pregnancy, but their mention alone is not
# confirmation that the beneficiary is pregnant. Only treat these terms as explicit
# confirmation; anything else must be confirmed by the worker in the review screen.
_EXPLICIT_PREGNANCY_PATTERNS = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"\bpregnan(?:t|cy|cies)\b",
        r"\bgestation(?:al)?\b",
        r"\b(?:garbha|garbhavati|garbhini|garabhavati)\b",
        r"गर्भवती|गर्भिणी|गर्भ|गरभवती",
        r"గర్భవతి|గర్భం|గర్భిణీ",
        r"கர்ப்ப|கர்ப்பிணி",
        r"গর্ভবতী|গর্ভ",
    )
)


def has_explicit_pregnancy_confirmation(transcript: str | None) -> bool:
    """Return True only when the transcript explicitly says the patient is pregnant."""
    if not transcript:
        return False
    return any(pattern.search(transcript) for pattern in _EXPLICIT_PREGNANCY_PATTERNS)


def require_explicit_beneficiary_type(
    extracted: "ExtractedVisit", transcript: str | None
) -> "ExtractedVisit":
    """Discard an inferred pregnancy category when the transcript never confirms it."""
    if extracted.beneficiary_type == "PREGNANT_WOMAN" and not has_explicit_pregnancy_confirmation(
        transcript
    ):
        extracted.beneficiary_type = None
        extracted.field_confidence.pop("beneficiary_type", None)
    return extracted


class BP(BaseModel):
    systolic: int = Field(ge=50, le=300)
    diastolic: int = Field(ge=30, le=200)


class NextVisit(BaseModel):
    date: Optional[str] = None
    relative: Optional[str] = None


class ExtractedVisit(BaseModel):
    beneficiary_name: Optional[str] = None
    ward: Optional[str] = None
    beneficiary_type: Optional[Literal["PREGNANT_WOMAN", "LACTATING_MOTHER", "INFANT", "CHILD"]] = Field(
        default=None,
        description=(
            "Set only when the transcript explicitly states the beneficiary type. "
            "Never infer PREGNANT_WOMAN from iron/IFA tablets, anaemia, BP, dizziness "
            "or other medicines; return null when unconfirmed."
        ),
    )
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

    @model_validator(mode="after")
    def _require_explicit_pregnancy(self, info: ValidationInfo) -> "ExtractedVisit":
        context = info.context or {}
        if "transcript" in context:
            require_explicit_beneficiary_type(self, context.get("transcript"))
        return self