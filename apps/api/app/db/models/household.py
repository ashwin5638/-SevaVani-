import uuid
from typing import Optional
from sqlalchemy import String, Text, Double, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class Household(Base):
    __tablename__ = "households"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    worker_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workers.id"), nullable=False, index=True)
    ward: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    head_of_household: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    address_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    lat: Mapped[Optional[float]] = mapped_column(Double, nullable=True)
    lng: Mapped[Optional[float]] = mapped_column(Double, nullable=True)

    worker: Mapped["Worker"] = relationship(back_populates="households")
    beneficiaries: Mapped[list["Beneficiary"]] = relationship(back_populates="household", lazy="selectin")

    __table_args__ = (Index("ix_households_worker_id", "worker_id"),)