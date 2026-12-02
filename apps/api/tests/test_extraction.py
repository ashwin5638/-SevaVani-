import pytest
from app.schemas.extraction import ExtractedVisit, BP, NextVisit


def test_extracted_visit_validation():
    data = {
        "beneficiary_name": "Lakshmi",
        "ward": "4",
        "beneficiary_type": "PREGNANT_WOMAN",
        "gestation_weeks": 28,
        "bp": {"systolic": 140, "diastolic": 90},
        "hemoglobin": 11.2,
        "weight_kg": 55.5,
        "symptoms": ["dizziness"],
        "ifa_tablets_given": 30,
        "vaccines_given": ["TT1"],
        "counselling": ["IFA compliance", "danger signs"],
        "next_visit": {"relative": "Friday"},
        "field_confidence": {"beneficiary_name": 0.9, "bp": 0.8},
    }
    extracted = ExtractedVisit.model_validate(data)
    assert extracted.beneficiary_name == "Lakshmi"
    assert extracted.bp.systolic == 140
    assert extracted.next_visit.relative == "Friday"


def test_iron_mention_does_not_infer_pregnancy():
    data = {
        "beneficiary_name": "Ram",
        "ward": "4",
        "beneficiary_type": "PREGNANT_WOMAN",
        "bp": {"systolic": 140, "diastolic": 90},
        "symptoms": ["fever", "dizziness"],
        "ifa_tablets_given": 30,
        "field_confidence": {"beneficiary_type": 0.9},
    }

    extracted = ExtractedVisit.model_validate(
        data,
        context={
            "transcript": (
                "VOD4 RAM has severe fever and has BP 140 by 90, dizziness "
                "and iron tablet given"
            )
        },
    )

    assert extracted.beneficiary_type is None
    assert "beneficiary_type" not in extracted.field_confidence
    assert extracted.ifa_tablets_given == 30


def test_explicit_pregnancy_with_iron_is_preserved():
    data = {
        "beneficiary_name": "Lakshmi",
        "beneficiary_type": "PREGNANT_WOMAN",
        "gestation_weeks": 28,
        "ifa_tablets_given": 30,
    }

    extracted = ExtractedVisit.model_validate(
        data,
        context={"transcript": "Seventh month pregnancy, iron tablets given"},
    )

    assert extracted.beneficiary_type == "PREGNANT_WOMAN"


def test_extracted_visit_to_visit_dict():
    extracted = ExtractedVisit(
        gestation_weeks=28,
        bp=BP(systolic=140, diastolic=90),
        hemoglobin=11.2,
        symptoms=["dizziness"],
        ifa_tablets_given=30,
        vaccines_given=["TT1"],
        next_visit=NextVisit(relative="Friday"),
    )
    visit_dict = extracted.to_visit_dict()
    assert visit_dict["gestation_weeks"] == 28
    assert visit_dict["bp_systolic"] == 140
    assert visit_dict["bp_diastolic"] == 90
    assert visit_dict["next_visit_relative"] == "Friday"


def test_invalid_bp():
    # systolic=50 is valid (ge=50 means >=50), diastolic=300 is invalid (le=200)
    with pytest.raises(ValueError):
        ExtractedVisit(bp={"systolic": 49, "diastolic": 90})  # systolic too low (<50)

    with pytest.raises(ValueError):
        ExtractedVisit(bp={"systolic": 140, "diastolic": 300})  # diastolic too high (>200)