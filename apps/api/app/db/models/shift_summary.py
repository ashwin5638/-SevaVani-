import uuid
from datetime import datetime, date, timezone
from typing import Optional
from sqlalchemy import String, Text, Date, DateTime, ForeignKey, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class ShiftSummary(Base):
    __tablename__ = "shift_summaries"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    worker_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workers.id"), nullable=False, index=True)
    summary_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    totals: Mapped[dict] = mapped_column(JSON, default=dict)
    pdf_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    worker: Mapped["Worker"] = relationship(back_populates="shift_summaries")

    __table_args__ = (
        Index("ix_shift_summaries_worker_date", "worker_id", "summary_date", unique=True),
    )