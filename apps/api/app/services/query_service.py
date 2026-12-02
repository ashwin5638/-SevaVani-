import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import date, timedelta
from app.db.models.vaccination import Vaccination, VaccinationStatus
from app.db.models.visit import Visit
from app.db.models.beneficiary import Beneficiary, BeneficiaryType
from app.db.models.household import Household
from app.db.models.worker import Worker
from app.pipeline.providers.stt.factory import get_stt_provider


async def process_voice_query(
    db: AsyncSession,
    worker: Worker,
    audio_bytes: bytes,
    note_id: uuid.UUID,
    language: str | None,
) -> dict:
    stt = get_stt_provider()
    transcript_result = await stt.transcribe(
        audio_bytes, f"{note_id}.m4a", language or worker.language
    )
    transcript = transcript_result.text.lower()

    intent, answer = await classify_and_answer(db, worker, transcript)

    return {
        "answer_text": answer,
        "answer_data": {"intent": intent, "transcript": transcript},
        "intent": intent,
        "confidence": transcript_result.segments[0].get("avg_logprob", 0.5) if transcript_result.segments else 0.5,
    }


async def classify_and_answer(db: AsyncSession, worker: Worker, transcript: str) -> tuple[str, str]:
    if any(w in transcript for w in ["vaccine", "टीका", "टीके", "vaccin", "টিকা", "వాక్సిన్"]):
        return await handle_vaccine_query(db, worker, transcript)

    if any(w in transcript for w in ["visit", "भेंट", "विज़िट", "भेट", "визит", "విజిట్"]):
        return await handle_visit_query(db, worker, transcript)

    if any(w in transcript for w in ["pregnant", "गर्भवती", "गरभवती", "गर्भिणी", "గర్భవతి"]):
        return await handle_pregnant_query(db, worker, transcript)

    return "unknown", "Sorry, I didn't understand. Try asking about vaccines, visits, or pregnant women."


async def handle_vaccine_query(db: AsyncSession, worker: Worker, transcript: str) -> tuple[str, str]:
    today = date.today()
    # Select the beneficiary name in the query instead of loading the
    # Vaccination.beneficiary relationship later: async sessions cannot lazily
    # load relationships outside greenlet_spawn, which caused a 500 here.
    result = await db.execute(
        select(
            Vaccination.beneficiary_id,
            Beneficiary.name,
            Vaccination.vaccine,
        )
        .join(Beneficiary, Vaccination.beneficiary_id == Beneficiary.id)
        .join(Household, Beneficiary.household_id == Household.id)
        .where(
            Household.worker_id == worker.id,
            Vaccination.status == VaccinationStatus.DUE,
            Vaccination.due_date <= today + timedelta(days=7),
        )
    )
    due = result.all()

    if not due:
        return "vaccine_query", "No vaccines due this week."

    by_beneficiary = {}
    for beneficiary_id, name, vaccine in due:
        if beneficiary_id not in by_beneficiary:
            by_beneficiary[beneficiary_id] = {"name": name, "vaccines": []}
        by_beneficiary[beneficiary_id]["vaccines"].append(vaccine)

    parts = []
    for info in by_beneficiary.values():
        parts.append(f"{info['name']}: {', '.join(info['vaccines'])}")

    return "vaccine_query", f"Vaccines due this week: {'; '.join(parts)}"


async def handle_visit_query(db: AsyncSession, worker: Worker, transcript: str) -> tuple[str, str]:
    today = date.today()
    result = await db.execute(
        select(Beneficiary.name, Visit.next_visit_date)
        .join(Beneficiary, Visit.beneficiary_id == Beneficiary.id)
        .join(Household, Beneficiary.household_id == Household.id)
        .where(
            Household.worker_id == worker.id,
            Visit.next_visit_date.is_not(None),
            Visit.next_visit_date <= today + timedelta(days=7),
        )
    )
    due = result.all()

    if not due:
        return "visit_query", "No visits due this week."

    parts = [f"{name} on {next_visit.strftime('%A')}" for name, next_visit in due]
    return "visit_query", f"Visits due this week: {'; '.join(parts)}"


async def handle_pregnant_query(db: AsyncSession, worker: Worker, transcript: str) -> tuple[str, str]:
    # Select only the columns needed. Beneficiary has no gestation_weeks column
    # (that lives on Visit), and lazily loading relationships in an async
    # session raises MissingGreenlet and surfaced as a generic 500.
    result = await db.execute(
        select(Beneficiary.name, Beneficiary.lmp_date, Beneficiary.edd)
        .join(Household, Beneficiary.household_id == Household.id)
        .where(
            Household.worker_id == worker.id,
            Beneficiary.type == BeneficiaryType.PREGNANT_WOMAN,
        )
    )
    pregnant = result.all()

    if not pregnant:
        return "pregnant_query", "No pregnant women in your area."

    today = date.today()
    parts = []
    for name, lmp_date, edd in pregnant:
        weeks = None
        if lmp_date:
            weeks = (today - lmp_date).days // 7
        elif edd:
            weeks = 40 - (edd - today).days // 7
        parts.append(f"{name} ({weeks} weeks)" if weeks and 1 <= weeks <= 42 else name)
    return "pregnant_query", f"Pregnant women: {'; '.join(parts)}"