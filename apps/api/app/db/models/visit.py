import uuid
from datetime import datetime, date, timezone
from typing import Optional
from sqlalchemy import String, Text, Integer, DateTime, Date, ForeignKey, JSON, Numeric, ARRAY, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class Visit(Base):
    __tablename__ = "visits"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    beneficiary_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("beneficiaries.id"), nullable=False, index=True)
    worker_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workers.id"), nullable=False, index=True)
    voice_note_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("voice_notes.id"), nullable=True)
    visit_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    gestation_weeks: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    bp_systolic: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    bp_diastolic: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    hemoglobin: Mapped[Optional[float]] = mapped_column(Numeric(4, 1), nullable=True)
    weight_kg: Mapped[Optional[float]] = mapped_column(Numeric(5, 2), nullable=True)
    temperature_c: Mapped[Optional[float]] = mapped_column(Numeric(4, 1), nullable=True)
    symptoms: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    ifa_tablets_given: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    counselling: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    next_visit_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)
    )

    beneficiary: Mapped["Beneficiary"] = relationship(back_populates="visits")
    worker: Mapped["Worker"] = relationship(back_populates="visits")
    voice_note: Mapped[Optional["VoiceNote"]] = relationship(back_populates="visits")

    __table_args__ = (
        Index("ix_visits_beneficiary_date", "beneficiary_id", "visit_date"),
        Index("ix_visits_worker_date", "worker_id", "visit_date"),
    )