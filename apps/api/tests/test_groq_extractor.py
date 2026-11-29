import json

import pytest

from app.core.config import settings
from app.pipeline.providers.llm import groq
from app.pipeline.providers.llm.groq import GroqExtractor


class MockResponse:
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
                                    "arguments": json.dumps(
                                        {
                                            "beneficiary_name": "Asha",
                                            "field_confidence": {"beneficiary_name": 0.9},
                                        }
                                    ),
                                }
                            }
                        ]
                    }
                }
            ]
        }


class MockAsyncClient:
    def __init__(self, timeout):
        self.timeout = timeout

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        return None

    async def post(self, url, headers, json):
        self.url = url
        self.headers = headers
        self.payload = json
        return MockResponse()


@pytest.mark.asyncio
async def test_groq_extractor_parses_visit_tool_call(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", "test-groq-key")
    monkeypatch.setattr(groq.httpx, "AsyncClient", MockAsyncClient)

    result = await GroqExtractor().extract("Asha visited today", "hi")

    assert result.beneficiary_name == "Asha"
    assert result.field_confidence == {"beneficiary_name": 0.9}


@pytest.mark.asyncio
async def test_groq_extractor_requires_groq_key(monkeypatch):
    monkeypatch.setattr(settings, "groq_api_key", None)

    with pytest.raises(ValueError, match="GROQ_API_KEY not configured"):
        await GroqExtractor().extract("Asha visited today", "hi")
