import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Optional
from sqlalchemy import String, Text, Integer, DateTime, ForeignKey, Enum as SQLEnum, JSON, Numeric, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base
import enum

if TYPE_CHECKING:
    from app.db.models.visit import Visit
    from app.db.models.worker import Worker


class VoiceNoteStatus(str, enum.Enum):
    UPLOADED = "UPLOADED"
    TRANSCRIBED = "TRANSCRIBED"
    EXTRACTED = "EXTRACTED"
    PENDING_REVIEW = "PENDING_REVIEW"
    CONFIRMED = "CONFIRMED"
    FAILED = "FAILED"


class VoiceNote(Base):
    __tablename__ = "voice_notes"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    worker_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workers.id"), nullable=False, index=True)
    audio_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    duration_sec: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    language_detected: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    transcript: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[VoiceNoteStatus] = mapped_column(SQLEnum(VoiceNoteStatus), default=VoiceNoteStatus.UPLOADED, nullable=False)
    extraction_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    confidence: Mapped[Optional[float]] = mapped_column(Numeric(3, 2), nullable=True)
    recorded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    worker: Mapped["Worker"] = relationship(back_populates="voice_notes")
    visits: Mapped[list["Visit"]] = relationship(back_populates="voice_note", lazy="selectin")

    __table_args__ = (Index("ix_voice_notes_worker_status", "worker_id", "status"),)