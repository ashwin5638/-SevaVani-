import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.config import settings
from app.pipeline.providers.stt.base import STTProvider, Transcript

GROQ_URL = "https://api.groq.com/openai/v1/audio/transcriptions"

SUPPORTED_LANGUAGES = {
    "en": "en",
    "english": "en",
    "hi": "hi",
    "hindi": "hi",
    "te": "te",
    "telugu": "te",
    "mr": "mr",
    "marathi": "mr",
    "ta": "ta",
    "tamil": "ta",
}

MEDICAL_PROMPT = (
    "ASHA home visit note. BP, haemoglobin, iron folic acid tablets, IFA, TT injection, "
    "ANC checkup, Penta, BCG, OPV, MR vaccine, pregnancy, weeks, weight, dizziness."
)


class RateLimited(Exception):
    def __init__(self, retry_after: str | None = None):
        self.retry_after = retry_after
        super().__init__(f"Rate limited, retry after {retry_after}")


class GroqSTT(STTProvider):
    @retry(
        stop=stop_after_attempt(4),
        wait=wait_exponential(min=2, max=30),
        retry=retry_if_exception_type((RateLimited, httpx.TransportError)),
    )
    async def transcribe(
        self, audio: bytes, filename: str, language: str | None = None
    ) -> Transcript:
        if not settings.groq_api_key:
            raise ValueError("GROQ_API_KEY not configured")

        data = {
            "model": settings.groq_stt_model,
            "response_format": "verbose_json",
            "temperature": "0",
            "prompt": MEDICAL_PROMPT,
        }
        if language:
            language_value = language.strip().casefold()
            language_code = SUPPORTED_LANGUAGES.get(language_value)
            if language_code is None:
                raise ValueError(f"Unsupported Groq transcription language: {language}")
            data["language"] = language_code

        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post(
                GROQ_URL,
                headers={"Authorization": f"Bearer {settings.groq_api_key}"},
                data=data,
                files={"file": (filename, audio, "audio/mp4")},
            )

        if r.status_code == 429:
            raise RateLimited(r.headers.get("retry-after"))
        r.raise_for_status()
        j = r.json()
        return Transcript(
            text=j["text"], language=j.get("language"), segments=j.get("segments", [])
        )