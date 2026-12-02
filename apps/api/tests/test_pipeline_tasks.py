import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from app.db.models.voice_note import VoiceNoteStatus
from app.pipeline import tasks
from app.schemas.extraction import ExtractedVisit


class FakeResult:
    def __init__(self, row):
        self.row = row

    def scalar_one_or_none(self):
        return self.row


class FakeSession:
    def __init__(self, voice_note):
        self.voice_note = voice_note
        self.execute = AsyncMock(return_value=FakeResult(voice_note))
        self.commit = AsyncMock()
        self.rollback = AsyncMock()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None


@pytest.mark.asyncio
async def test_note_without_extracted_name_waits_for_review(monkeypatch):
    voice_note = SimpleNamespace(
        id=uuid.uuid4(),
        worker_id=uuid.uuid4(),
        audio_url="file:///app/local-storage/audio/note.m4a",
        language_detected="en",
        status=VoiceNoteStatus.UPLOADED,
        transcript=None,
        extraction_json=None,
        confidence=None,
    )
    db = FakeSession(voice_note)
    monkeypatch.setattr(tasks, "async_session_maker", lambda: db)

    stt = SimpleNamespace(
        transcribe=AsyncMock(
            return_value=SimpleNamespace(text="A visit", language="en")
        )
    )
    monkeypatch.setattr(tasks, "get_stt_provider", Mock(return_value=stt))
    storage = SimpleNamespace(
        get_object=Mock(return_value={"Body": b"audio"})
    )
    monkeypatch.setattr(tasks, "get_storage", Mock(return_value=storage))
    extractor = SimpleNamespace(
        extract=AsyncMock(return_value=ExtractedVisit(beneficiary_name=None))
    )
    monkeypatch.setattr(tasks, "GroqExtractor", Mock(return_value=extractor))
    matcher = AsyncMock(return_value={"status": "NOT_FOUND", "candidates": []})
    monkeypatch.setattr(tasks, "match_beneficiary", matcher)

    await tasks._process_voice_note(voice_note.id)

    assert voice_note.status == VoiceNoteStatus.PENDING_REVIEW
    assert voice_note.extraction_json["match"] == {
        "status": "NOT_FOUND",
        "candidates": [],
    }
    matcher.assert_awaited_once_with(db, voice_note.worker_id, None, None)
    assert db.commit.await_count == 2


@pytest.mark.asyncio
async def test_pipeline_discards_unconfirmed_pregnancy_from_iron(monkeypatch):
    transcript = (
        "VOD4 RAM has severe fever and has BP 140 by 90, dizziness and iron tablet given"
    )
    voice_note = SimpleNamespace(
        id=uuid.uuid4(),
        worker_id=uuid.uuid4(),
        audio_url="file:///app/local-storage/audio/note.m4a",
        language_detected="en",
        status=VoiceNoteStatus.UPLOADED,
        transcript=None,
        extraction_json=None,
        confidence=None,
    )
    db = FakeSession(voice_note)
    monkeypatch.setattr(tasks, "async_session_maker", lambda: db)

    stt = SimpleNamespace(
        transcribe=AsyncMock(return_value=SimpleNamespace(text=transcript, language="en"))
    )
    monkeypatch.setattr(tasks, "get_stt_provider", Mock(return_value=stt))
    storage = SimpleNamespace(get_object=Mock(return_value={"Body": b"audio"}))
    monkeypatch.setattr(tasks, "get_storage", Mock(return_value=storage))
    extractor = SimpleNamespace(
        extract=AsyncMock(
            return_value=ExtractedVisit(
                beneficiary_name="Ram",
                beneficiary_type="PREGNANT_WOMAN",
                ifa_tablets_given=30,
            )
        )
    )
    monkeypatch.setattr(tasks, "GroqExtractor", Mock(return_value=extractor))
    monkeypatch.setattr(
        tasks,
        "match_beneficiary",
        AsyncMock(return_value={"status": "NOT_FOUND", "candidates": []}),
    )

    await tasks._process_voice_note(voice_note.id)

    assert voice_note.extraction_json["beneficiary_type"] is None
    assert voice_note.extraction_json["ifa_tablets_given"] == 30
