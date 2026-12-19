from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class AccessibilityEquipment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "accessibility_equipment"

    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    quantity_total: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    quantity_available: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    additional_fee: Mapped[float] = mapped_column(Numeric(10, 2), default=0, nullable=False)
    compatible_vehicle_categories: Mapped[Optional[str]] = mapped_column(
        String(160), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class AccessibilityRequest(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "accessibility_requests"

    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    request_category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    required_equipment: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    equipment_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("accessibility_equipment.id", ondelete="SET NULL"),
        nullable=True,
    )
    preferred_schedule: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    supporting_doc_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    supporting_doc_stored: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    additional_cost: Mapped[float] = mapped_column(Numeric(10, 2), default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="Submitted", nullable=False, index=True)
    assigned_vehicle_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("vehicles.id", ondelete="SET NULL"), nullable=True
    )
    assigned_instructor_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("instructors.id", ondelete="SET NULL"), nullable=True
    )
    admin_remarks: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    student: Mapped["Student"] = relationship("Student")
    equipment: Mapped[Optional["AccessibilityEquipment"]] = relationship("AccessibilityEquipment")
    assigned_vehicle: Mapped[Optional["Vehicle"]] = relationship("Vehicle")
    assigned_instructor: Mapped[Optional["Instructor"]] = relationship("Instructor")
