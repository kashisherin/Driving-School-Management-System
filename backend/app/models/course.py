from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Course(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "courses"

    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    licence_category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False)
    total_sessions: Mapped[int] = mapped_column(Integer, nullable=False)
    session_duration_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    base_fee: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    additional_charges: Mapped[float] = mapped_column(Numeric(12, 2), default=0, nullable=False)
    additional_charges_note: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    eligibility_info: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    features: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    available_schedules: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    vehicle_category_required: Mapped[str] = mapped_column(String(40), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)


class CourseRegistration(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "course_registrations"

    registration_number: Mapped[str] = mapped_column(
        String(40), unique=True, nullable=False, index=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("courses.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(32), default="Draft", nullable=False, index=True)
    applicant_full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    applicant_phone: Mapped[str] = mapped_column(String(32), nullable=False)
    applicant_dob: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    applicant_address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    preferred_language: Mapped[str] = mapped_column(String(16), default="en", nullable=False)
    preferred_schedule: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    total_fee: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    payment_status: Mapped[str] = mapped_column(String(32), default="Pending", nullable=False)
    ai_conversation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("ai_conversations.id", ondelete="SET NULL"), nullable=True
    )
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    admin_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    student: Mapped["Student"] = relationship("Student")
    course: Mapped["Course"] = relationship("Course")
    documents: Mapped[list["RegistrationDocument"]] = relationship(
        "RegistrationDocument", back_populates="registration", cascade="all, delete-orphan"
    )


class RegistrationDocument(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "registration_documents"

    registration_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("course_registrations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    document_type: Mapped[str] = mapped_column(String(64), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    content_type: Mapped[str] = mapped_column(String(128), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    verification_status: Mapped[str] = mapped_column(String(32), default="Pending", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    registration: Mapped["CourseRegistration"] = relationship(
        "CourseRegistration", back_populates="documents"
    )
