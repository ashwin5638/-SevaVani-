import uuid
from datetime import date, timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.services.query_service import (
    classify_and_answer,
    handle_pregnant_query,
    handle_vaccine_query,
    handle_visit_query,
)


@pytest.mark.asyncio
async def test_classify_vaccine_query():
    db = AsyncMock()
    worker = MagicMock()
    worker.id = "test-id"

    mock_result = MagicMock()
    mock_result.all.return_value = []
    db.execute.return_value = mock_result

    intent, answer = await classify_and_answer(db, worker, "who has pending vaccines today")
    assert intent == "vaccine_query"


@pytest.mark.asyncio
async def test_classify_visit_query():
    db = AsyncMock()
    worker = MagicMock()
    worker.id = "test-id"

    mock_result = MagicMock()
    mock_result.all.return_value = []
    db.execute.return_value = mock_result

    intent, answer = await classify_and_answer(db, worker, "who has visits due this week")
    assert intent == "visit_query"


@pytest.mark.asyncio
async def test_classify_pregnant_query():
    db = AsyncMock()
    worker = MagicMock()
    worker.id = "test-id"

    mock_result = MagicMock()
    mock_result.all.return_value = []
    db.execute.return_value = mock_result

    intent, answer = await classify_and_answer(db, worker, "list pregnant women")
    assert intent == "pregnant_query"


@pytest.mark.asyncio
async def test_classify_unknown():
    db = AsyncMock()
    worker = MagicMock()
    worker.id = "test-id"

    intent, answer = await classify_and_answer(db, worker, "what is the weather")
    assert intent == "unknown"


@pytest.mark.asyncio
async def test_vaccine_query_uses_selected_beneficiary_name():
    db = AsyncMock()
    worker = MagicMock()
    worker.id = "test-id"
    beneficiary_id = uuid.uuid4()

    mock_result = MagicMock()
    mock_result.all.return_value = [
        (beneficiary_id, "Lakshmi", "Penta1"),
        (beneficiary_id, "Lakshmi", "OPV1"),
    ]
    db.execute.return_value = mock_result

    intent, answer = await handle_vaccine_query(db, worker, "vaccine")

    assert intent == "vaccine_query"
    assert answer == "Vaccines due this week: Lakshmi: Penta1, OPV1"


@pytest.mark.asyncio
async def test_visit_query_uses_selected_beneficiary_name():
    db = AsyncMock()
    worker = MagicMock()
    worker.id = "test-id"
    next_visit = date(2026, 12, 1)

    mock_result = MagicMock()
    mock_result.all.return_value = [("Lakshmi", next_visit)]
    db.execute.return_value = mock_result

    intent, answer = await handle_visit_query(db, worker, "visits")

    assert intent == "visit_query"
    assert answer == f"Visits due this week: Lakshmi on {next_visit.strftime('%A')}"


@pytest.mark.asyncio
async def test_pregnant_query_uses_selected_columns():
    db = AsyncMock()
    worker = MagicMock()
    worker.id = "test-id"
    lmp = date.today() - timedelta(weeks=20)

    mock_result = MagicMock()
    mock_result.all.return_value = [("Lakshmi", lmp, None)]
    db.execute.return_value = mock_result

    intent, answer = await handle_pregnant_query(db, worker, "pregnant")

    assert intent == "pregnant_query"
    assert answer == "Pregnant women: Lakshmi (20 weeks)"