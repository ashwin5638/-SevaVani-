import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from app.db.models.alert import Alert
from app.db.models.beneficiary import BeneficiaryType
from app.db.models.visit import Visit
from app.services import visit_service


@pytest.mark.asyncio
async def test_create_visit_from_extraction_creates_high_bp_alert(monkeypatch):
    worker_id = uuid.uuid4()
    visit_id = uuid.uuid4()
    beneficiary = SimpleNamespace(
        id=uuid.uuid4(),
        type=BeneficiaryType.PREGNANT_WOMAN,
    )
    voice_note = SimpleNamespace(
        id=uuid.uuid4(),
        worker_id=worker_id,
        recorded_at=None,
        extraction_json={
            "beneficiary_name": "Asha",
            "beneficiary_type": "PREGNANT_WOMAN",
            "bp": {"systolic": 140, "diastolic": 90},
        },
    )

    db = Mock()
    added: list[object] = []
    db.add.side_effect = added.append

    async def flush() -> None:
        for item in added:
            if isinstance(item, Visit) and item.id is None:
                item.id = visit_id

    db.flush = AsyncMock(side_effect=flush)
    db.refresh = AsyncMock()
    notification = AsyncMock()
    monkeypatch.setattr(
        "app.pipeline.providers.push.fcm.send_alert_notification",
        notification,
    )

    visit = await visit_service.create_visit_from_extraction(db, voice_note, beneficiary)

    created_visits = [item for item in added if isinstance(item, Visit)]
    created_alerts = [item for item in added if isinstance(item, Alert)]
    assert visit is created_visits[0]
    assert len(created_visits) == 1
    assert [alert.rule_id for alert in created_alerts] == ["BP_HIGH"]
    notification.assert_awaited_once()
