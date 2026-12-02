from app.pipeline.celery_app import celery_app
from app.pipeline.providers.stt.factory import get_stt_provider
from app.pipeline.providers.llm.groq import GroqExtractor
from app.pipeline.providers.storage.s3 import get_storage
from app.core.config import settings
from app.db.session import async_session_maker, engine
from app.db.models.voice_note import VoiceNote, VoiceNoteStatus
from app.services.beneficiary_matcher import match_beneficiary
from app.schemas.extraction import require_explicit_beneficiary_type
from app.services.reminder_service import schedule_visit_reminders, schedule_vaccine_reminders
import structlog
import asyncio
import uuid
from collections.abc import Awaitable

logger = structlog.get_logger(__name__)


async def _run_with_engine_cleanup(coroutine: Awaitable[None]) -> None:
    try:
        await coroutine
    finally:
        await engine.dispose()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def process_voice_note_task(self: object, note_id: str) -> None:
    note_uuid = uuid.UUID(note_id)
    asyncio.run(_run_with_engine_cleanup(_process_voice_note(note_uuid)))


async def _process_voice_note(note_id: uuid.UUID) -> None:
    async with async_session_maker() as db:
        from sqlalchemy import select
        result = await db.execute(select(VoiceNote).where(VoiceNote.id == note_id))
        voice_note = result.scalar_one_or_none()
        if not voice_note:
            logger.error("voice_note_not_found", note_id=str(note_id))
            return

        try:
            if not voice_note.audio_url:
                raise ValueError("Voice note has no audio URL")

            stt = get_stt_provider()
            storage = get_storage()

            # Extract key from audio_url (works for both S3 and local)
            if voice_note.audio_url.startswith("file://"):
                key = voice_note.audio_url.replace(f"file://{settings.local_storage_path}/{settings.s3_bucket}/", "")
            else:
                key = voice_note.audio_url.replace(f"{settings.s3_endpoint}/{settings.s3_bucket}/", "")

            response = storage.get_object(Bucket=settings.s3_bucket, Key=key)
            audio_bytes = response["Body"]

            transcript_result = await stt.transcribe(
                audio_bytes,
                f"{note_id}.m4a",
                voice_note.language_detected,
            )
            voice_note.transcript = transcript_result.text
            voice_note.language_detected = transcript_result.language or voice_note.language_detected
            voice_note.status = VoiceNoteStatus.TRANSCRIBED
            await db.commit()

            extractor = GroqExtractor()
            extracted = await extractor.extract(transcript_result.text, voice_note.language_detected)
            extracted = require_explicit_beneficiary_type(extracted, transcript_result.text)
            extraction = extracted.model_dump()
            match = await match_beneficiary(
                db,
                voice_note.worker_id,
                extracted.beneficiary_name,
                extracted.ward,
            )
            extraction["match"] = match
            voice_note.extraction_json = extraction
            voice_note.confidence = sum(extracted.field_confidence.values()) / len(extracted.field_confidence) if extracted.field_confidence else 0.5
            voice_note.status = (
                VoiceNoteStatus.EXTRACTED
                if match["status"] == "MATCHED"
                else VoiceNoteStatus.PENDING_REVIEW
            )
            await db.commit()

            logger.info("voice_note_extracted", note_id=str(note_id))

        except Exception:
            logger.exception("voice_note_processing_failed", note_id=str(note_id))
            await db.rollback()
            failed_note = await db.get(VoiceNote, note_id)
            if failed_note:
                failed_note.status = VoiceNoteStatus.FAILED
                await db.commit()
            raise


@celery_app.task
def send_reminders_task() -> None:
    asyncio.run(_run_with_engine_cleanup(_send_reminders()))


async def _send_reminders() -> None:
    async with async_session_maker() as db:
        await schedule_visit_reminders(db)
        await schedule_vaccine_reminders(db)