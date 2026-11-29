from app.core.config import settings
from app.pipeline.providers.stt.base import STTProvider
from app.pipeline.providers.stt.groq import GroqSTT
from app.pipeline.providers.stt.local import LocalSTT


_stt_provider: STTProvider | None = None


def get_stt_provider() -> STTProvider:
    global _stt_provider
    if _stt_provider is not None:
        return _stt_provider

    if settings.stt_provider == "groq":
        _stt_provider = GroqSTT()
    elif settings.stt_provider == "local":
        _stt_provider = LocalSTT()
    else:
        raise ValueError(f"Unknown STT_PROVIDER: {settings.stt_provider}")

    return _stt_provider