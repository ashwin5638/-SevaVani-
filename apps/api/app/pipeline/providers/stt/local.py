from app.pipeline.providers.stt.base import STTProvider, Transcript
from app.core.config import settings


class LocalSTT(STTProvider):
    async def transcribe(self, audio: bytes, filename: str, language: str | None = None) -> Transcript:
        raise NotImplementedError("Local STT not implemented yet. Use faster-whisper with a Telugu fine-tune.")