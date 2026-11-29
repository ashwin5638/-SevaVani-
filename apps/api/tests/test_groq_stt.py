import pytest

from app.core.config import settings
from app.pipeline.providers.stt import groq
from app.pipeline.providers.stt.groq import GroqSTT


class MockResponse:
    status_code = 200

    def raise_for_status(self):
        pass

    def json(self):
        return {"text": "Asha visit", "language": "hi", "segments": []}


class MockAsyncClient:
    request = None

    def __init__(self, timeout):
        self.timeout = timeout

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        return None

    async def post(self, url, headers, data, files):
        MockAsyncClient.request = {"url": url, "data": data, "files": files}
        return MockResponse()


@pytest.mark.asyncio
@pytest.mark.parametrize(("language", "expected_language"), [("hi", "hi"), ("Hindi", "hi")])
async def test_groq_stt_sends_m4a_and_normalizes_language(
    monkeypatch, language, expected_language
):
    monkeypatch.setattr(settings, "groq_api_key", "test-groq-key")
    monkeypatch.setattr(groq.httpx, "AsyncClient", MockAsyncClient)

    result = await GroqSTT().transcribe(b"audio", "voice.m4a", language)

    assert result.text == "Asha visit"
    assert MockAsyncClient.request["data"]["language"] == expected_language
    assert MockAsyncClient.request["files"]["file"] == (
        "voice.m4a",
        b"audio",
        "audio/mp4",
    )
