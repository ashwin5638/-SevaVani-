from datetime import date, datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.clinical.evaluate import evaluate
from app.db.models.alert import Alert
from app.db.models.beneficiary import Beneficiary
from app.db.models.vaccination import Vaccination, VaccinationStatus
from app.db.models.voice_note import VoiceNote
from app.db.models.visit import Visit
from app.schemas.extraction import ExtractedVisit


async def create_visit_from_extraction(
    db: AsyncSession, voice_note: VoiceNote, beneficiary: Beneficiary
) -> Visit:
    extraction = voice_note.extraction_json
    if not extraction:
        raise ValueError("Voice note has no extracted visit details")

    extracted = ExtractedVisit.model_validate(extraction)

    visit_data = extracted.to_visit_dict()
    visit = Visit(
        beneficiary_id=beneficiary.id,
        worker_id=voice_note.worker_id,
        voice_note_id=voice_note.id,
        visit_date=voice_note.recorded_at or datetime.now(timezone.utc),
        **visit_data,
    )
    db.add(visit)
    await db.flush()

    await handle_vaccines(db, beneficiary, extracted.vaccines_given)

    vitals = {
        "type": beneficiary.type.value,
        "bp_systolic": visit.bp_systolic,
        "bp_diastolic": visit.bp_diastolic,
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


async def handle_vaccines(
    db: AsyncSession, beneficiary: Beneficiary, vaccines_given: list[str]
) -> None:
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