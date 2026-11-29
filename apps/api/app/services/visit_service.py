import uuid
from datetime import date, datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.clinical.evaluate import evaluate
from app.db.models.alert import Alert
from app.db.models.beneficiary import Beneficiary, BeneficiaryType
from app.db.models.household import Household
from app.db.models.vaccination import Vaccination, VaccinationStatus
from app.db.models.visit import Visit
from app.schemas.extraction import ExtractedVisit


async def create_visit_from_extraction(db: AsyncSession, voice_note) -> Visit:
    extraction = voice_note.extraction_json
    if not extraction:
        return None

    extracted = ExtractedVisit.model_validate(extraction)

    beneficiary = await find_or_create_beneficiary(db, voice_note.worker_id, extracted)

    visit_data = extracted.to_visit_dict()
    visit = Visit(
        beneficiary_id=beneficiary.id,
        worker_id=voice_note.worker_id,
        voice_note_id=voice_note.id,
        visit_date=voice_note.recorded_at or datetime.now(timezone.utc),
        **visit_data,
    )
    db.add(visit)

    await handle_vaccines(db, beneficiary, extracted.vaccines_given)

    vitals = {
        "type": beneficiary.type.value,
        "bp": (
            (visit.bp_systolic, visit.bp_diastolic)
            if visit.bp_systolic and visit.bp_diastolic
            else None
        ),
        "hemoglobin": visit.hemoglobin,
        "symptoms": visit.symptoms or [],
        "gestation_weeks": visit.gestation_weeks,
    }
    alerts = evaluate(vitals)
    from app.pipeline.providers.push.fcm import send_alert_notification

    for alert in alerts:
        db_alert = Alert(
            beneficiary_id=beneficiary.id,
            visit_id=visit.id,
            severity=alert.severity,
            rule_id=alert.rule_id,
            rule_version=alert.rule_version,
            message_key=alert.message_key,
            referral_advised=alert.referral_advised,
        )
        db.add(db_alert)
        await send_alert_notification(db, db_alert)

    await db.flush()
    await db.refresh(visit)
    return visit


async def find_or_create_beneficiary(
    db: AsyncSession, worker_id: uuid.UUID, extracted: ExtractedVisit
) -> Beneficiary:
    from app.services.beneficiary_matcher import find_matching_beneficiary

    beneficiary = await find_matching_beneficiary(
        db, worker_id, extracted.beneficiary_name, extracted.ward
    )
    if beneficiary:
        return beneficiary

    household = await get_or_create_household(db, worker_id, extracted.ward)

    beneficiary = Beneficiary(
        household_id=household.id,
        type=extracted.beneficiary_type or BeneficiaryType.PREGNANT_WOMAN,
        name=extracted.beneficiary_name or "Unknown",
        is_high_risk=False,
    )
    db.add(beneficiary)
    await db.flush()
    return beneficiary


async def get_or_create_household(db: AsyncSession, worker_id: uuid.UUID, ward: str | None):
    if not ward:
        ward = "Unknown"

    result = await db.execute(
        select(Household).where(Household.worker_id == worker_id, Household.ward == ward)
    )
    household = result.scalar_one_or_none()
    if household:
        return household

    household = Household(worker_id=worker_id, ward=ward, head_of_household=ward)
    db.add(household)
    await db.flush()
    return household


async def handle_vaccines(db: AsyncSession, beneficiary: Beneficiary, vaccines_given: list[str]):
    for vaccine in vaccines_given:
        result = await db.execute(
            select(Vaccination).where(
                Vaccination.beneficiary_id == beneficiary.id,
                Vaccination.vaccine == vaccine,
                Vaccination.status == VaccinationStatus.DUE,
            )
        )
        vaccination = result.scalar_one_or_none()
        if vaccination:
            vaccination.status = VaccinationStatus.GIVEN
            vaccination.given_date = date.today()
        else:
            vaccination = Vaccination(
                beneficiary_id=beneficiary.id,
                vaccine=vaccine,
                due_date=date.today(),
                given_date=date.today(),
                status=VaccinationStatus.GIVEN,
            )
            db.add(vaccination)