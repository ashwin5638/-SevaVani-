import pytest
from unittest.mock import AsyncMock, MagicMock
from app.services.query_service import classify_and_answer, handle_vaccine_query, handle_visit_query


@pytest.mark.asyncio
async def test_classify_vaccine_query():
    db = AsyncMock()
    worker = MagicMock()
    worker.id = "test-id"

    intent, answer = await classify_and_answer(db, worker, "who has pending vaccines today")
    assert intent == "vaccine_query"


@pytest.mark.asyncio
async def test_classify_visit_query():
    db = AsyncMock()
    worker = MagicMock()
    worker.id = "test-id"

    intent, answer = await classify_and_answer(db, worker, "who has visits due this week")
    assert intent == "visit_query"


@pytest.mark.asyncio
async def test_classify_pregnant_query():
    db = AsyncMock()
    worker = MagicMock()
    worker.id = "test-id"

    intent, answer = await classify_and_answer(db, worker, "list pregnant women")
    assert intent == "pregnant_query"


@pytest.mark.asyncio
async def test_classify_unknown():
    db = AsyncMock()
    worker = MagicMock()
    worker.id = "test-id"

    intent, answer = await classify_and_answer(db, worker, "what is the weather")
    assert intent == "unknown"