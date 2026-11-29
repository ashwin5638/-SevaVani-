from dataclasses import dataclass
from typing import Optional
from abc import ABC, abstractmethod


@dataclass
class Transcript:
    text: str
    language: Optional[str] = None
    segments: list[dict] = None


class STTProvider(ABC):
    @abstractmethod
    async def transcribe(self, audio: bytes, filename: str, language: Optional[str] = None) -> Transcript:
        pass