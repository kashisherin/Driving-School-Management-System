from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional

from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Evaluation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "evaluations"

    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True
    )
    instructor_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("instructors.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    session_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("driving_sessions.id", ondelete="SET NULL"), nullable=True
    )
    lesson_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    skills_practised: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    mistakes_observed: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    comments: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recommended_improvement: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    lesson_completion_status: Mapped[str] = mapped_column(
        String(32), default="Completed", nullable=False
    )

    student: Mapped["Student"] = relationship("Student")
    instructor: Mapped["Instructor"] = relationship("Instructor")
    scores: Mapped[list["EvaluationScore"]] = relationship(
        "EvaluationScore", back_populates="evaluation", cascade="all, delete-orphan"
    )


class EvaluationScore(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "evaluation_scores"
    __table_args__ = (
        UniqueConstraint("evaluation_id", "skill_key", name="uq_eval_skill_key"),
    )

    evaluation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("evaluations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    skill_key: Mapped[str] = mapped_column(String(48), nullable=False)
    skill_label: Mapped[str] = mapped_column(String(80), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)

    evaluation: Mapped["Evaluation"] = relationship("Evaluation", back_populates="scores")


class StudentProgress(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "student_progress"

    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("students.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    total_classes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    classes_completed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completion_percentage: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    latest_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    overall_average: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    test_readiness: Mapped[str] = mapped_column(
        String(40), default="Needs More Practice", nullable=False
    )
    next_milestone: Mapped[str] = mapped_column(
        String(160), default="Complete initial orientation session", nullable=False
    )
    weak_areas: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_evaluated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    student: Mapped["Student"] = relationship("Student", back_populates="progress")
