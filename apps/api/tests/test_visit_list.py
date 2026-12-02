import uuid
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy.dialects import postgresql

from app.api.v1.visits import list_visits


class FakeResult:
    def __init__(self, rows):
        self.rows = rows

    def scalars(self):
        return self

    def all(self):
        return self.rows


class FakeDatabase:
    def __init__(self, rows):
        self.rows = rows
        self.statement = None

    async def execute(self, statement):
        self.statement = statement
        return FakeResult(self.rows)


@pytest.mark.asyncio
async def test_today_visits_require_a_beneficiary_and_return_its_name():
    beneficiary_id = uuid.uuid4()
    visit = SimpleNamespace(
        id=uuid.uuid4(),
        beneficiary_id=beneficiary_id,
        beneficiary=SimpleNamespace(name="Lakshmi"),
        visit_date=datetime.now(timezone.utc),
        gestation_weeks=None,
        bp_systolic=None,
        bp_diastolic=None,
        next_visit_date=None,
    )
    db = FakeDatabase([visit])

    visits = await list_visits(
        beneficiary_id=None,
        visit_date="today",
        limit=50,
        offset=0,
        db=db,
        current_worker=SimpleNamespace(id=uuid.uuid4()),
    )

    compiled_query = str(db.statement.compile(dialect=postgresql.dialect()))
    assert "visits.beneficiary_id IS NOT NULL" in compiled_query
    assert len(visits) == 1
    assert visits[0].beneficiary_id == beneficiary_id
    assert visits[0].beneficiary_name == "Lakshmi"
