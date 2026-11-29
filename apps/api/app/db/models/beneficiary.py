import uuid
from datetime import datetime, date, timezone
from typing import Optional
from sqlalchemy import String, Text, Date, DateTime, ForeignKey, Boolean, Enum as SQLEnum, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base
import enum


class BeneficiaryType(str, enum.Enum):
    PREGNANT_WOMAN = "PREGNANT_WOMAN"
    LACTATING_MOTHER = "LACTATING_MOTHER"
    INFANT = "INFANT"
    CHILD = "CHILD"


class Beneficiary(Base):
    __tablename__ = "beneficiaries"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    household_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("households.id"), nullable=False, index=True)
    type: Mapped[BeneficiaryType] = mapped_column(SQLEnum(BeneficiaryType), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    dob: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    lmp_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    edd: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    mother_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("beneficiaries.id"), nullable=True)
    is_high_risk: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_given_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc)
    )

    household: Mapped["Household"] = relationship(back_populates="beneficiaries")
    mother: Mapped[Optional["Beneficiary"]] = relationship(remote_side=[id], backref="children")
    visits: Mapped[list["Visit"]] = relationship(back_populates="beneficiary", lazy="selectin")
    vaccinations: Mapped[list["Vaccination"]] = relationship(back_populates="beneficiary", lazy="selectin")
    alerts: Mapped[list["Alert"]] = relationship(back_populates="beneficiary", lazy="selectin")

    __table_args__ = (
        Index("ix_beneficiaries_household_id", "household_id"),
        Index("ix_beneficiaries_type", "type"),
    )