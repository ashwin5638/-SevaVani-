from celery import chain, group
from app.pipeline.celery_app import celery_app
from app.pipeline.providers.stt.factory import get_stt_provider
from app.pipeline.providers.llm.claude import ClaudeExtractor
from app.pipeline.providers.storage.s3 import get_storage
from app.core.config import settings
from app.db.session import async_session_maker
from app.db.models.voice_note import VoiceNote, VoiceNoteStatus
from app.services.visit_service import create_visit_from_extraction
from app.services.reminder_service import schedule_visit_reminders, schedule_vaccine_reminders
import structlog
import asyncio
import uuid

logger = structlog.get_logger(__name__)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def process_voice_note_task(self, note_id: str):
    note_uuid = uuid.UUID(note_id)
    asyncio.run(_process_voice_note(note_uuid))


async def _process_voice_note(note_id: uuid.UUID):
    async with async_session_maker() as db:
        from sqlalchemy import select
        result = await db.execute(select(VoiceNote).where(VoiceNote.id == note_id))
        voice_note = result.scalar_one_or_none()
        if not voice_note:
            logger.error("voice_note_not_found", note_id=str(note_id))
            return

        try:
            voice_note.status = VoiceNoteStatus.TRANSCRIBED
            await db.flush()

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
                f"{note_id}.aac",
                voice_note.language_detected,
            )
            voice_note.transcript = transcript_result.text
            voice_note.language_detected = transcript_result.language or voice_note.language_detected
            await db.flush()

            voice_note.status = VoiceNoteStatus.EXTRACTED
            await db.flush()

            extractor = ClaudeExtractor()
            extracted = await extractor.extract(transcript_result.text, voice_note.language_detected)
            voice_note.extraction_json = extracted.model_dump()
            voice_note.confidence = sum(extracted.field_confidence.values()) / len(extracted.field_confidence) if extracted.field_confidence else 0.5
            await db.flush()

            logger.info("voice_note_extracted", note_id=str(note_id), extraction=extracted.model_dump())

        except Exception as e:
            logger.exception("voice_note_processing_failed", note_id=str(note_id), error=str(e))
            voice_note.status = VoiceNoteStatus.FAILED
            await db.flush()
            raise


@celery_app.task
def send_reminders_task():
    asyncio.run(_send_reminders())


async def _send_reminders():
    async with async_session_maker() as db:
        await schedule_visit_reminders(db)
        await schedule_vaccine_reminders(db)