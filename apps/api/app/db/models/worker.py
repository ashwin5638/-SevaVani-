import uuid
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import String, Text, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base
import enum


class WorkerRole(str, enum.Enum):
    ASHA = "ASHA"
    ANGANWADI = "ANGANWADI"
    ANM = "ANM"
    SUPERVISOR = "SUPERVISOR"


class Worker(Base):
    __tablename__ = "workers"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    phone: Mapped[Optional[str]] = mapped_column(String(20), unique=True, nullable=True, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), unique=True, nullable=True, index=True)
    hashed_password: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[WorkerRole] = mapped_column(SQLEnum(WorkerRole), nullable=False)
    language: Mapped[str] = mapped_column(String(10), default="te")
    phc_id: Mapped[Optional[uuid.UUID]] = mapped_column(nullable=True)
    village: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    district: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    households: Mapped[list["Household"]] = relationship(back_populates="worker", lazy="selectin")
    voice_notes: Mapped[list["VoiceNote"]] = relationship(back_populates="worker", lazy="selectin")
    visits: Mapped[list["Visit"]] = relationship(back_populates="worker", lazy="selectin")
    device_tokens: Mapped[list["DeviceToken"]] = relationship(back_populates="worker", lazy="selectin")
    shift_summaries: Mapped[list["ShiftSummary"]] = relationship(back_populates="worker", lazy="selectin")


class DeviceToken(Base):
    __tablename__ = "device_tokens"

    token: Mapped[str] = mapped_column(String(255), primary_key=True)
    worker_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workers.id"), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    worker: Mapped["Worker"] = relationship(back_populates="device_tokens")