import json

import pytest

from app.core.config import settings
from app.pipeline.providers.llm import groq
from app.pipeline.providers.llm.groq import GroqExtractor


DEFAULT_ARGUMENTS = {
    "beneficiary_name": "Asha",
    "field_confidence": {"beneficiary_name": 0.9},
}


class MockResponse:
    def __init__(self, arguments=None):
        self.arguments = DEFAULT_ARGUMENTS if arguments is None else arguments

    def raise_for_status(self):
        pass

    def json(self):
        return {
            "choices": [
                {
                    "message": {
                        "tool_calls": [
                            {
                                "function": {
                                    "name": "extract_visit",
                                    "arguments": json.dumps(self.arguments),
                                }
                            }
                        ]
                    }
                }
            ]
        }


class MockAsyncClient:
    def __init__(self, timeout, arguments=None):
        self.timeout = timeout
        self.arguments = arguments

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        return None

    async def post(self, url, headers, json):
        self.url = url
        self.headers = headers
        self.payload = json
        return MockResponse(self.arguments)


@pytest.mark.asyncio
async def test_groq_extractor_parses_visit_tool_call(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "test-groq-key")
    monkeypatch.setattr(groq.httpx, "AsyncClient", MockAsyncClient)

    result = await GroqExtractor().extract("Asha visited today", "hi")

    assert result.beneficiary_name == "Asha"
    assert result.field_confidence == {"beneficiary_name": 0.9}


@pytest.mark.asyncio
async def test_groq_extractor_discards_pregnancy_inferred_from_iron(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "test-groq-key")
    clients = []

    def client_factory(timeout):
        client = MockAsyncClient(
            timeout,
            arguments={
                "beneficiary_name": "Ram",
                "beneficiary_type": "PREGNANT_WOMAN",
                "bp": {"systolic": 140, "diastolic": 90},
                "ifa_tablets_given": 30,
                "field_confidence": {"beneficiary_type": 0.9},
            },
        )
        clients.append(client)
        return client

    monkeypatch.setattr(groq.httpx, "AsyncClient", client_factory)
    transcript = (
        "VOD4 RAM has severe fever and has BP 140 by 90, dizziness and iron tablet given"
    )

    result = await GroqExtractor().extract(transcript, "en")

    assert result.beneficiary_type is None
    assert result.ifa_tablets_given == 30
    assert "beneficiary_type" not in result.field_confidence
    system_prompt = clients[0].payload["messages"][0]["content"]
    assert "Do not infer PREGNANT_WOMAN" in system_prompt


@pytest.mark.asyncio
async def test_groq_extractor_requires_groq_key(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", None)

    with pytest.raises(ValueError, match="GROQ_API_KEY not configured"):
        await GroqExtractor().extract("Asha visited today", "hi")
