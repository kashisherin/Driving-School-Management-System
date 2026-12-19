from __future__ import annotations

import uuid
from datetime import date
from typing import Optional

from sqlalchemy import Date, ForeignKey, Integer, Numeric, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Vehicle(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "vehicles"

    vehicle_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    registration_number: Mapped[str] = mapped_column(
        String(40), unique=True, nullable=False, index=True
    )
    category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    transmission: Mapped[str] = mapped_column(String(32), default="Manual", nullable=False)
    fuel_type: Mapped[str] = mapped_column(String(32), default="Petrol", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="Available", nullable=False, index=True)
    odometer_km: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_accessible: Mapped[bool] = mapped_column(default=False, nullable=False)
    accessibility_features: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    insurance_expiry: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    fitness_expiry: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    pollution_expiry: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    last_service_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    next_service_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    gps_device_id: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)

    maintenance_records: Mapped[list["VehicleMaintenance"]] = relationship(
        "VehicleMaintenance", back_populates="vehicle", cascade="all, delete-orphan"
    )
    documents: Mapped[list["VehicleDocument"]] = relationship(
        "VehicleDocument", back_populates="vehicle", cascade="all, delete-orphan"
    )


class VehicleMaintenance(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "vehicle_maintenance"

    vehicle_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("vehicles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reported_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    report_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    severity: Mapped[str] = mapped_column(String(24), default="Medium", nullable=False)
    cost: Mapped[Optional[float]] = mapped_column(Numeric(12, 2), nullable=True)
    fuel_liters: Mapped[Optional[float]] = mapped_column(Numeric(8, 2), nullable=True)
    service_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="Open", nullable=False, index=True)

    vehicle: Mapped["Vehicle"] = relationship("Vehicle", back_populates="maintenance_records")


class VehicleDocument(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "vehicle_documents"

    vehicle_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("vehicles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    doc_type: Mapped[str] = mapped_column(String(64), nullable=False)
    document_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    issued_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True, index=True)
    file_path: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    vehicle: Mapped["Vehicle"] = relationship("Vehicle", back_populates="documents")
