import pytest
from app.clinical.evaluate import evaluate


CASES = [
    ({"type": "PREGNANT_WOMAN", "bp": (140, 90), "symptoms": []}, ["BP_HIGH"]),
    ({"type": "PREGNANT_WOMAN", "bp": (140, 90), "symptoms": ["dizziness"]}, ["BP_HIGH", "BP_HIGH_SYMPTOMS"]),
    ({"type": "PREGNANT_WOMAN", "bp": (165, 112), "symptoms": []}, ["BP_HIGH", "BP_SEVERE"]),
    ({"type": "PREGNANT_WOMAN", "hemoglobin": 6.5}, ["HB_SEVERE"]),
    ({"type": "PREGNANT_WOMAN", "hemoglobin": 9.5}, ["HB_ANAEMIA"]),
    ({"type": "PREGNANT_WOMAN", "symptoms": ["bleeding"]}, ["DANGER_SIGNS"]),
]


@pytest.mark.parametrize("vitals,expected", CASES)
def test_rules(vitals, expected):
    vitals_copy = vitals.copy()
    if "bp" in vitals_copy:
        vitals_copy["bp_systolic"] = vitals_copy["bp"][0]
        vitals_copy["bp_diastolic"] = vitals_copy["bp"][1]
        del vitals_copy["bp"]
    alerts = evaluate(vitals_copy)
    assert sorted(a.rule_id for a in alerts) == sorted(expected)