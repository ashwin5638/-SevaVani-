import uuid
from datetime import datetime, date, timezone
from typing import Optional
from sqlalchemy import String, Date, DateTime, ForeignKey, Enum as SQLEnum, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base
import enum


class VaccinationStatus(str, enum.Enum):
    DUE = "DUE"
    GIVEN = "GIVEN"
    MISSED = "MISSED"


class Vaccination(Base):
    __tablename__ = "vaccinations"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    beneficiary_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("beneficiaries.id"), nullable=False, index=True)
    vaccine: Mapped[str] = mapped_column(String(100), nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    given_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    status: Mapped[VaccinationStatus] = mapped_column(SQLEnum(VaccinationStatus), default=VaccinationStatus.DUE, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)
    )

    beneficiary: Mapped["Beneficiary"] = relationship(back_populates="vaccinations")

    __table_args__ = (
        Index("ix_vaccinations_status_due_date", "status", "due_date"),
        Index("ix_vaccinations_beneficiary_vaccine", "beneficiary_id", "vaccine"),
    )