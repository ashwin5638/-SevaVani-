import uuid
from types import SimpleNamespace

import pytest

from app.services.beneficiary_matcher import match_beneficiary


class FakeResult:
    def __init__(self, beneficiaries):
        self.beneficiaries = beneficiaries

    def scalars(self):
        return self

    def all(self):
        return self.beneficiaries


class FakeDatabase:
    def __init__(self, beneficiaries):
        self.beneficiaries = beneficiaries

    async def execute(self, _statement):
        return FakeResult(self.beneficiaries)


def beneficiary(name: str, worker_id: uuid.UUID, ward: str = "Ward 1"):
    return SimpleNamespace(
        id=uuid.uuid4(),
        name=name,
        type=SimpleNamespace(value="PREGNANT_WOMAN"),
        household=SimpleNamespace(worker_id=worker_id, ward=ward),
    )


@pytest.mark.asyncio
async def test_match_beneficiary_matches_transliteration_variants():
    worker_id = uuid.uuid4()
    beneficiaries = [beneficiary("Ram", worker_id), beneficiary("Lakshmi", worker_id)]
    db = FakeDatabase(beneficiaries)

    ram_match = await match_beneficiary(db, worker_id, "ROM garu", None)
    lakshmi_match = await match_beneficiary(db, worker_id, "Laxmi", None)

    assert ram_match["status"] == "MATCHED"
    assert ram_match["candidates"][0]["id"] == str(beneficiaries[0].id)
    assert lakshmi_match["status"] == "MATCHED"
    assert lakshmi_match["candidates"][0]["id"] == str(beneficiaries[1].id)


@pytest.mark.asyncio
async def test_match_beneficiary_returns_ambiguous_for_multiple_similar_names():
    worker_id = uuid.uuid4()
    db = FakeDatabase(
        [beneficiary("Ram", worker_id), beneficiary("Rom", worker_id)]
    )

    match = await match_beneficiary(db, worker_id, "Ram", None)

    assert match["status"] == "AMBIGUOUS"
    assert len(match["candidates"]) == 2


@pytest.mark.asyncio
async def test_match_beneficiary_returns_not_found_for_unrelated_name():
    worker_id = uuid.uuid4()
    db = FakeDatabase([beneficiary("Lakshmi", worker_id)])

    match = await match_beneficiary(db, worker_id, "Zubin", None)

    assert match["status"] == "NOT_FOUND"


@pytest.mark.asyncio
async def test_match_beneficiary_never_returns_another_workers_beneficiaries():
    worker_id = uuid.uuid4()
    other_worker_id = uuid.uuid4()
    own_beneficiary = beneficiary("Ram", worker_id)
    other_beneficiary = beneficiary("Ram", other_worker_id)
    db = FakeDatabase([own_beneficiary, other_beneficiary])

    match = await match_beneficiary(db, worker_id, "Ram", None)

    assert [candidate["id"] for candidate in match["candidates"]] == [
        str(own_beneficiary.id)
    ]
