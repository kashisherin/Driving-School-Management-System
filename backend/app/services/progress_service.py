from __future__ import annotations

import uuid
from typing import Dict, List

from sqlalchemy.orm import Session, joinedload

from app.db.base import utcnow
from app.models import Course, DrivingSession, Evaluation, Student, StudentProgress

SKILLS_CATALOG: List[Dict[str, str]] = [
    {"key": "steering_control", "label": "Steering Control"},
    {"key": "gear_control", "label": "Gear Control"},
    {"key": "clutch_coordination", "label": "Clutch Coordination"},
    {"key": "braking", "label": "Braking"},
    {"key": "acceleration_control", "label": "Acceleration Control"},
    {"key": "traffic_awareness", "label": "Traffic Awareness"},
    {"key": "road_discipline", "label": "Road Discipline"},
    {"key": "parking", "label": "Parking"},
    {"key": "reverse_driving", "label": "Reverse Driving"},
    {"key": "mirror_usage", "label": "Mirror Usage"},
]

SKILL_KEY_TO_LABEL = {s["key"]: s["label"] for s in SKILLS_CATALOG}


def recalculate_student_progress(db: Session, student_id: uuid.UUID) -> StudentProgress:
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise ValueError("Student not found")

    course = db.query(Course).filter(Course.id == student.course_id).first() if student.course_id else None
    scheduled_count = (
        db.query(DrivingSession).filter(DrivingSession.student_id == student_id).count()
    )
    completed_sessions = (
        db.query(DrivingSession)
        .filter(DrivingSession.student_id == student_id, DrivingSession.status == "Completed")
        .count()
    )

    total_classes = course.total_sessions if course else max(scheduled_count, completed_sessions, 0)
    completion_pct = round(min(100.0, (completed_sessions / total_classes) * 100.0), 1) if total_classes > 0 else 0.0

    evaluations = (
        db.query(Evaluation)
        .options(joinedload(Evaluation.scores))
        .filter(Evaluation.student_id == student_id)
        .order_by(Evaluation.lesson_date.desc(), Evaluation.created_at.desc())
        .all()
    )

    latest_score = round(evaluations[0].overall_score, 1) if evaluations else None
    overall_average = (
        round(sum(e.overall_score for e in evaluations) / len(evaluations), 1)
        if evaluations
        else None
    )

    skill_totals: Dict[str, List[float]] = {}
    for ev in evaluations:
        for sc in ev.scores:
            skill_totals.setdefault(sc.skill_key, []).append(sc.score)

    weak_areas: List[str] = []
    for key, values in skill_totals.items():
        avg = sum(values) / len(values)
        if avg < 6.5:
            weak_areas.append(SKILL_KEY_TO_LABEL.get(key, key.replace("_", " ").title()))

    if completed_sessions >= max(1, int(total_classes * 0.8)) and (overall_average or 0) >= 7.5:
        readiness = "Test Ready"
        milestone = "Complete mock driving test and final sign-off"
    elif completed_sessions >= max(1, int(total_classes * 0.5)) and (overall_average or 0) >= 6.0:
        readiness = "Nearly Ready"
        milestone = (
            f"Focus on {', '.join(weak_areas[:2])}" if weak_areas else "Practice urban traffic & parking manoeuvres"
        )
    else:
        readiness = "Needs More Practice"
        if completed_sessions == 0:
            milestone = "Complete initial orientation and vehicle controls lesson"
        elif weak_areas:
            milestone = f"Build confidence in {', '.join(weak_areas[:2])}"
        else:
            milestone = "Continue progressive road and control sessions"

    progress = db.query(StudentProgress).filter(StudentProgress.student_id == student_id).first()
    if not progress:
        progress = StudentProgress(student_id=student_id)
        db.add(progress)

    progress.total_classes = total_classes
    progress.classes_completed = completed_sessions
    progress.completion_percentage = completion_pct
    progress.latest_score = latest_score
    progress.overall_average = overall_average
    progress.test_readiness = readiness
    progress.next_milestone = milestone
    progress.weak_areas = ", ".join(weak_areas) if weak_areas else None
    progress.last_evaluated_at = utcnow() if evaluations else None
    db.flush()
    return progress
