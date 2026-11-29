import uuid
from unittest.mock import AsyncMock, Mock

import pytest

from app.db.models.household import Household
from app.services.visit_service import get_or_create_household


@pytest.mark.asyncio
async def test_get_or_create_household_creates_household_when_missing():
    db = Mock()
    result = Mock()
    result.scalar_one_or_none.return_value = None
    db.execute = AsyncMock(return_value=result)
    db.flush = AsyncMock()

    household = await get_or_create_household(db, uuid.uuid4(), "Ward 1")

    assert isinstance(household, Household)
    assert household.ward == "Ward 1"
    assert household.head_of_household == "Ward 1"
    db.add.assert_called_once_with(household)
    db.flush.assert_awaited_once()
