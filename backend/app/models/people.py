from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class Student(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "students"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    registration_code: Mapped[str] = mapped_column(
        String(40), unique=True, nullable=False, index=True
    )
    date_of_birth: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    emergency_contact: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    course_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("courses.id", ondelete="SET NULL"), nullable=True, index=True
    )
    preferred_time_label: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    registration_status: Mapped[str] = mapped_column(
        String(32), default="Draft", nullable=False, index=True
    )
    assigned_vehicle_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("vehicles.id", ondelete="SET NULL"), nullable=True
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    user: Mapped["User"] = relationship("User", back_populates="student_profile")
    course: Mapped[Optional["Course"]] = relationship("Course", foreign_keys=[course_id])
    assigned_vehicle: Mapped[Optional["Vehicle"]] = relationship(
        "Vehicle", foreign_keys=[assigned_vehicle_id]
    )
    assignments: Mapped[list["InstructorAssignment"]] = relationship(
        "InstructorAssignment", back_populates="student"
    )
    progress: Mapped[Optional["StudentProgress"]] = relationship(
        "StudentProgress", back_populates="student", uselist=False
    )


class Instructor(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "instructors"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    instructor_code: Mapped[str] = mapped_column(
        String(40), unique=True, nullable=False, index=True
    )
    licence_number: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    qualifications: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    experience_years: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    specializations: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    max_students: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    availability_status: Mapped[str] = mapped_column(
        String(32), default="Available", nullable=False, index=True
    )
    assigned_vehicle_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("vehicles.id", ondelete="SET NULL"), nullable=True
    )
    is_accessibility_certified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="instructor_profile")
    assigned_vehicle: Mapped[Optional["Vehicle"]] = relationship(
        "Vehicle", foreign_keys=[assigned_vehicle_id]
    )
    assignments: Mapped[list["InstructorAssignment"]] = relationship(
        "InstructorAssignment", back_populates="instructor"
    )


class InstructorAssignment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "instructor_assignments"
    __table_args__ = (
        UniqueConstraint("student_id", "is_active", name="uq_active_student_assignment"),
    )

    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    instructor_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("instructors.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assigned_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    unassigned_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[Optional[bool]] = mapped_column(Boolean, default=True, nullable=True, index=True)
    reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    student: Mapped["Student"] = relationship("Student", back_populates="assignments")
    instructor: Mapped["Instructor"] = relationship("Instructor", back_populates="assignments")
