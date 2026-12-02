import re
import unicodedata
import uuid
from typing import Literal, TypedDict

from rapidfuzz import fuzz
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models.beneficiary import Beneficiary
from app.db.models.household import Household

MatchStatus = Literal["MATCHED", "AMBIGUOUS", "NOT_FOUND"]


class MatchCandidate(TypedDict):
    id: str
    name: str
    type: str
    ward: str | None
    score: float


class BeneficiaryMatch(TypedDict):
    status: MatchStatus
    candidates: list[MatchCandidate]


_HONORIFICS = {"garu", "amma", "bai", "ji"}
_TRANSLITERATION_VARIANTS = (
    ("ksh", "x"),
    ("chh", "ch"),
    ("sh", "s"),
    ("ph", "f"),
    ("bh", "b"),
    ("th", "t"),
    ("dh", "d"),
    ("kh", "k"),
    ("gh", "g"),
)


def _normalize_name(name: str) -> str:
    decomposed = unicodedata.normalize("NFKD", name).casefold()
    without_marks = "".join(char for char in decomposed if not unicodedata.combining(char))
    tokens = re.findall(r"[^\W_]+", without_marks, flags=re.UNICODE)
    return " ".join(token for token in tokens if token not in _HONORIFICS)


def _phonetic_key(name: str) -> str:
    key = _normalize_name(name)
    for source, target in _TRANSLITERATION_VARIANTS:
        key = key.replace(source, target)
    return re.sub(r"[aeiou]", "a", key)


def _name_score(extracted_name: str, beneficiary_name: str) -> float:
    normalized_extracted = _normalize_name(extracted_name)
    normalized_beneficiary = _normalize_name(beneficiary_name)
    if not normalized_extracted or not normalized_beneficiary:
        return 0

    return max(
        fuzz.WRatio(normalized_extracted, normalized_beneficiary),
        fuzz.WRatio(_phonetic_key(extracted_name), _phonetic_key(beneficiary_name)),
    )


async def match_beneficiary(
    db: AsyncSession,
    worker_id: uuid.UUID,
    extracted_name: str | None,
    ward: str | None,
) -> BeneficiaryMatch:
    if not extracted_name or not _normalize_name(extracted_name):
        return {"status": "NOT_FOUND", "candidates": []}

    result = await db.execute(
        select(Beneficiary)
        .options(selectinload(Beneficiary.household))
        .join(Household)
        .where(Household.worker_id == worker_id)
    )
    beneficiaries = [
        beneficiary
        for beneficiary in result.scalars().all()
        if beneficiary.household.worker_id == worker_id
    ]

    extracted_ward = ward.casefold().strip() if ward else None
    candidates: list[MatchCandidate] = [
        {
            "id": str(beneficiary.id),
            "name": beneficiary.name,
            "type": beneficiary.type.value,
            "ward": beneficiary.household.ward,
            "score": round(_name_score(extracted_name, beneficiary.name), 1),
        }
        for beneficiary in beneficiaries
    ]
    candidates.sort(
        key=lambda candidate: (
            -candidate["score"],
            -int(bool(extracted_ward and candidate["ward"] and candidate["ward"].casefold().strip() == extracted_ward)),
            candidate["name"].casefold(),
        )
    )
    top_candidates = candidates[:3]
    high_confidence_matches = [candidate for candidate in candidates if candidate["score"] >= 90]
    possible_matches = [candidate for candidate in candidates if candidate["score"] >= 70]

    if len(high_confidence_matches) == 1:
        status: MatchStatus = "MATCHED"
    elif len(possible_matches) > 1:
        status = "AMBIGUOUS"
    else:
        status = "NOT_FOUND"

    return {"status": status, "candidates": top_candidates}
