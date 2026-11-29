import json
from pathlib import Path
from typing import Any
from pydantic import BaseModel, Field
from dataclasses import dataclass
from app.core.config import settings


class RuleCondition(BaseModel):
    field: str
    operator: str
    value: Any
    beneficiary_type: list[str] | None = None


class Rule(BaseModel):
    id: str
    name: str
    conditions: list[RuleCondition]
    severity: str = Field(pattern=r'^(INFO|WARNING|URGENT)$')
    message_key: str
    referral_advised: bool = False
    version: str = "1.0"


class RulesConfig(BaseModel):
    version: str
    rules: list[Rule]


_rules_cache: RulesConfig | None = None


def load_rules() -> RulesConfig:
    global _rules_cache
    if _rules_cache is not None:
        return _rules_cache

    rules_path = Path(__file__).parent / "rules.v1.json"
    if not rules_path.exists():
        _rules_cache = RulesConfig(version="1.0", rules=get_default_rules())
        return _rules_cache

    with open(rules_path) as f:
        data = json.load(f)
    _rules_cache = RulesConfig.model_validate(data)
    return _rules_cache


def get_default_rules() -> list[Rule]:
    return [
        Rule(
            id="BP_HIGH",
            name="High Blood Pressure in Pregnancy",
            conditions=[
                RuleCondition(field="bp_systolic", operator=">=", value=140, beneficiary_type=["PREGNANT_WOMAN"]),
                RuleCondition(field="bp_diastolic", operator=">=", value=90, beneficiary_type=["PREGNANT_WOMAN"]),
            ],
            severity="WARNING",
            message_key="alert.bp_high",
            referral_advised=True,
        ),
        Rule(
            id="BP_SEVERE",
            name="Severe Hypertension",
            conditions=[
                RuleCondition(field="bp_systolic", operator=">=", value=160),
                RuleCondition(field="bp_diastolic", operator=">=", value=110),
            ],
            severity="URGENT",
            message_key="alert.bp_severe",
            referral_advised=True,
        ),
        Rule(
            id="BP_HIGH_SYMPTOMS",
            name="High BP with Danger Signs",
            conditions=[
                RuleCondition(field="bp_systolic", operator=">=", value=140),
                RuleCondition(field="symptoms", operator="contains_any", value=["headache", "blurred_vision", "swelling", "dizziness"]),
            ],
            severity="URGENT",
            message_key="alert.bp_high_symptoms",
            referral_advised=True,
        ),
        Rule(
            id="HB_SEVERE",
            name="Severe Anaemia",
            conditions=[
                RuleCondition(field="hemoglobin", operator="<", value=7),
            ],
            severity="URGENT",
            message_key="alert.hb_severe",
            referral_advised=True,
        ),
        Rule(
            id="HB_ANAEMIA",
            name="Anaemia in Pregnancy",
            conditions=[
                RuleCondition(field="hemoglobin", operator="<=", value=10.9, beneficiary_type=["PREGNANT_WOMAN"]),
                RuleCondition(field="hemoglobin", operator=">=", value=7, beneficiary_type=["PREGNANT_WOMAN"]),
            ],
            severity="WARNING",
            message_key="alert.hb_anaemia",
        ),
        Rule(
            id="ANC_MISSED",
            name="ANC Visit Overdue",
            conditions=[
                RuleCondition(field="days_since_last_anc", operator=">", value=7, beneficiary_type=["PREGNANT_WOMAN"]),
            ],
            severity="WARNING",
            message_key="alert.anc_missed",
        ),
        Rule(
            id="VACCINE_OVERDUE",
            name="Vaccine Overdue",
            conditions=[
                RuleCondition(field="vaccine_overdue", operator="=", value=True),
            ],
            severity="WARNING",
            message_key="alert.vaccine_overdue",
        ),
        Rule(
            id="DANGER_SIGNS",
            name="Obstetric Danger Signs",
            conditions=[
                RuleCondition(field="symptoms", operator="contains_any", value=["bleeding", "convulsions", "reduced_fetal_movement", "fever", "severe_headache", "vision_changes"]),
            ],
            severity="URGENT",
            message_key="alert.danger_signs",
            referral_advised=True,
        ),
    ]


@dataclass
class Alert:
    rule_id: str
    rule_version: str
    severity: str
    message_key: str
    referral_advised: bool


def evaluate(vitals: dict) -> list[Alert]:
    rules = load_rules()
    alerts = []

    for rule in rules.rules:
        if rule.conditions:
            if all(check_condition(vitals, cond) for cond in rule.conditions):
                alerts.append(
                    Alert(
                        rule_id=rule.id,
                        rule_version=rule.version,
                        severity=rule.severity,
                        message_key=rule.message_key,
                        referral_advised=rule.referral_advised,
                    )
                )

    return alerts


def check_condition(vitals: dict, cond: RuleCondition) -> bool:
    if cond.beneficiary_type and vitals.get("type") not in cond.beneficiary_type:
        return False

    value = vitals.get(cond.field)
    if value is None:
        return False

    if cond.operator == ">=":
        return value >= cond.value
    elif cond.operator == "<=":
        return value <= cond.value
    elif cond.operator == ">":
        return value > cond.value
    elif cond.operator == "<":
        return value < cond.value
    elif cond.operator == "=":
        return value == cond.value
    elif cond.operator == "contains_any":
        if isinstance(value, list):
            return any(v in cond.value for v in value)
        return value in cond.value

    return False