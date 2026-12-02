import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.voice_notes import confirm_voice_note
from app.core.deps import get_current_worker, get_db
from app.db.models.alert import Alert
from app.db.models.beneficiary import BeneficiaryType
from app.db.models.visit import Visit
from app.db.models.voice_note import VoiceNote, VoiceNoteStatus
from app.schemas.voice_note import VoiceNoteConfirmRequest


class FakeResult:
    def __init__(self, row):
        self.row = row

    def scalar_one_or_none(self):
        return self.row


def test_confirm_endpoint_requires_a_beneficiary():
    app = FastAPI()
    from app.api.v1.voice_notes import router

    app.include_router(router, prefix="/v1")
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_current_worker] = lambda: SimpleNamespace(
        id=uuid.uuid4()
    )

    response = TestClient(app).post(
        f"/v1/voice-notes/{uuid.uuid4()}/confirm",
        json={},
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_confirm_endpoint_is_idempotent_and_creates_bp_high_alert(monkeypatch):
    worker_id = uuid.uuid4()
    beneficiary_id = uuid.uuid4()
    household = SimpleNamespace(ward="Ward 1")
    beneficiary = SimpleNamespace(
        id=beneficiary_id,
        name="Lakshmi",
        type=BeneficiaryType.PREGNANT_WOMAN,
        household=household,
    )
    voice_note = VoiceNote(
        id=uuid.uuid4(),
        worker_id=worker_id,
        status=VoiceNoteStatus.EXTRACTED,
        extraction_json={
            "beneficiary_name": "Laxmi",
            "beneficiary_type": "PREGNANT_WOMAN",
            "bp": {"systolic": 140, "diastolic": 90},
        },
        confidence=0.9,
        created_at=datetime.now(timezone.utc),
    )
    visit_id = uuid.uuid4()
    db = Mock()
    added = []
    db.add.side_effect = added.append

    async def flush():
        for item in added:
            if isinstance(item, Visit) and item.id is None:
                item.id = visit_id

    db.flush = AsyncMock(side_effect=flush)
    db.refresh = AsyncMock()
    existing_visit = SimpleNamespace(id=visit_id)
    db.execute = AsyncMock(
        side_effect=[
            FakeResult(voice_note),
            FakeResult(beneficiary),
            FakeResult(voice_note),
            FakeResult(existing_visit),
        ]
    )
    notification = AsyncMock()
    monkeypatch.setattr(
        "app.pipeline.providers.push.fcm.send_alert_notification",
        notification,
    )
    request = VoiceNoteConfirmRequest(beneficiary_id=beneficiary_id)

    first_response = await confirm_voice_note(
        voice_note.id, request, db, SimpleNamespace(id=worker_id)
    )
    second_response = await confirm_voice_note(
        voice_note.id, request, db, SimpleNamespace(id=worker_id)
    )

    created_visits = [item for item in added if isinstance(item, Visit)]
    created_alerts = [item for item in added if isinstance(item, Alert)]
    assert voice_note.status == VoiceNoteStatus.CONFIRMED
    assert len(created_visits) == 1
    assert [alert.rule_id for alert in created_alerts] == ["BP_HIGH"]
    assert first_response.visit_reference == second_response.visit_reference
    notification.assert_awaited_once()
