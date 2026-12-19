from __future__ import annotations

import uuid
from datetime import date
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session, joinedload

from app.db.base import utcnow
from app.models import (
    Course,
    CourseRegistration,
    DrivingSession,
    Evaluation,
    Invoice,
    Student,
    StudentProgress,
    TimeSlot,
    User,
)
from app.services.audit_service import log_audit
from app.services.notification_service import create_notification, notify_admins
from app.services.progress_service import recalculate_student_progress


def tool_list_courses(db: Session, category_filter: Optional[str] = None) -> List[Dict[str, Any]]:
    query = db.query(Course).filter(Course.is_active.is_(True), Course.deleted_at.is_(None))
    if category_filter:
        cat = category_filter.strip().lower()
        courses = [
            c
            for c in query.order_by(Course.base_fee.asc()).all()
            if cat in c.licence_category.lower()
            or cat in c.name.lower()
            or cat in (c.description or "").lower()
            or cat in c.vehicle_category_required.lower()
        ]
    else:
        courses = query.order_by(Course.base_fee.asc()).all()

    return [
        {
            "id": str(c.id),
            "code": c.code,
            "name": c.name,
            "licence_category": c.licence_category,
            "duration_days": c.duration_days,
            "total_sessions": c.total_sessions,
            "session_duration_minutes": c.session_duration_minutes,
            "base_fee": float(c.base_fee),
            "additional_charges": float(c.additional_charges),
            "total_fee": float(c.base_fee) + float(c.additional_charges),
            "additional_charges_note": c.additional_charges_note,
            "features": c.features,
            "available_schedules": c.available_schedules,
            "eligibility_info": c.eligibility_info,
        }
        for c in courses
    ]


def tool_get_available_slots(db: Session, category: Optional[str] = None) -> List[Dict[str, Any]]:
    query = (
        db.query(TimeSlot)
        .options(joinedload(TimeSlot.instructor), joinedload(TimeSlot.vehicle))
        .filter(TimeSlot.status == "Available", TimeSlot.slot_date >= date.today())
    )
    if category:
        query = query.filter(TimeSlot.vehicle_category.ilike(f"%{category}%"))
    slots = query.order_by(TimeSlot.slot_date.asc(), TimeSlot.start_time.asc()).limit(10).all()
    return [
        {
            "id": str(s.id),
            "slot_date": s.slot_date.isoformat(),
            "start_time": s.start_time.strftime("%H:%M"),
            "end_time": s.end_time.strftime("%H:%M"),
            "vehicle_category": s.vehicle_category,
            "vehicle_name": s.vehicle.name if s.vehicle else None,
            "is_released_slot": s.is_released_slot,
        }
        for s in slots
    ]


def tool_get_student_evaluation_summary(db: Session, student_id: uuid.UUID) -> Dict[str, Any]:
    progress = db.query(StudentProgress).filter(StudentProgress.student_id == student_id).first()
    evaluations = (
        db.query(Evaluation)
        .options(joinedload(Evaluation.scores))
        .filter(Evaluation.student_id == student_id)
        .order_by(Evaluation.lesson_date.desc())
        .limit(5)
        .all()
    )
    skill_avgs: Dict[str, List[float]] = {}
    for ev in evaluations:
        for sc in ev.scores:
            skill_avgs.setdefault(sc.skill_label, []).append(sc.score)

    averaged = {k: round(sum(v) / len(v), 1) for k, v in skill_avgs.items()}
    weakest = sorted(averaged.items(), key=lambda x: x[1])[:3]
    strongest = sorted(averaged.items(), key=lambda x: x[1], reverse=True)[:3]

    return {
        "total_evaluations": len(evaluations),
        "classes_completed": progress.classes_completed if progress else 0,
        "total_classes": progress.total_classes if progress else 0,
        "overall_average": progress.overall_average if progress else None,
        "latest_score": progress.latest_score if progress else None,
        "test_readiness": progress.test_readiness if progress else "Needs More Practice",
        "skill_averages": averaged,
        "weakest_skills": [{"skill": k, "score": v} for k, v in weakest],
        "strongest_skills": [{"skill": k, "score": v} for k, v in strongest],
        "recent_mistakes": [e.mistakes_observed for e in evaluations if e.mistakes_observed][:3],
        "recent_recommendations": [
            e.recommended_improvement for e in evaluations if e.recommended_improvement
        ][:3],
    }


def tool_create_registration(
    db: Session,
    *,
    user: User,
    course_id: uuid.UUID,
    full_name: str,
    phone: str,
    date_of_birth: Optional[str],
    address: Optional[str],
    preferred_language: str,
    preferred_schedule: Optional[str],
    conversation_id: Optional[uuid.UUID] = None,
) -> CourseRegistration:
    student = db.query(Student).filter(Student.user_id == user.id, Student.deleted_at.is_(None)).first()
    if not student:
        raise ValueError("Student profile not found")

    course = db.query(Course).filter(Course.id == course_id, Course.is_active.is_(True)).first()
    if not course:
        raise ValueError("Selected course is no longer available")

    total_fee = float(course.base_fee) + float(course.additional_charges)
    seq = db.query(CourseRegistration).count() + 1
    reg_number = f"FG-{utcnow().strftime('%Y%m')}-{seq:04d}-{uuid.uuid4().hex[:3].upper()}"

    registration = CourseRegistration(
        registration_number=reg_number,
        student_id=student.id,
        course_id=course.id,
        status="Submitted",
        applicant_full_name=full_name.strip(),
        applicant_phone=phone.strip(),
        applicant_dob=date_of_birth,
        applicant_address=address,
        preferred_language=preferred_language or "en",
        preferred_schedule=preferred_schedule,
        total_fee=total_fee,
        payment_status="Pending",
        ai_conversation_id=conversation_id,
        submitted_at=utcnow(),
    )
    db.add(registration)

    student.course_id = course.id
    student.registration_status = "Submitted"
    student.registration_code = reg_number
    if address:
        student.address = address
    if preferred_schedule:
        student.preferred_time_label = preferred_schedule
    user.phone = phone.strip()
    user.preferred_language = preferred_language or "en"

    invoice = Invoice(
        invoice_number=f"INV-{utcnow().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}",
        student_id=student.id,
        course_id=course.id,
        description=f"Course Fee: {course.name} ({course.code})",
        total_amount=total_fee,
        paid_amount=0,
        currency="INR",
        status="Unpaid",
    )
    db.add(invoice)
    db.flush()

    recalculate_student_progress(db, student.id)
    create_notification(
        db,
        user_id=user.id,
        event_type="registration_submitted",
        title="Registration Submitted",
        message=(
            f"Your registration {reg_number} for {course.name} has been submitted "
            "and is awaiting administrator verification."
        ),
        entity_type="course_registration",
        entity_id=registration.id,
    )
    notify_admins(
        db,
        event_type="registration_submitted",
        title="New Course Registration",
        message=f"{full_name} submitted registration {reg_number} for {course.name}.",
        entity_type="course_registration",
        entity_id=registration.id,
    )
    log_audit(
        db,
        action="REGISTRATION_SUBMITTED",
        entity_type="course_registration",
        entity_id=registration.id,
        actor=user,
        new_value={"registration_number": reg_number, "course": course.code, "via": "ai_assistant"},
    )
    db.commit()
    db.refresh(registration)
    return registration


def tool_get_student_upcoming_sessions(db: Session, student_id: uuid.UUID) -> List[Dict[str, Any]]:
    sessions = (
        db.query(DrivingSession)
        .options(joinedload(DrivingSession.vehicle))
        .filter(
            DrivingSession.student_id == student_id,
            DrivingSession.status == "Scheduled",
            DrivingSession.session_date >= date.today(),
        )
        .order_by(DrivingSession.session_date.asc(), DrivingSession.start_time.asc())
        .limit(8)
        .all()
    )
    return [
        {
            "id": str(s.id),
            "date": s.session_date.isoformat(),
            "start_time": s.start_time.strftime("%H:%M"),
            "end_time": s.end_time.strftime("%H:%M"),
            "topic": s.topic,
            "vehicle": s.vehicle.name if s.vehicle else None,
        }
        for s in sessions
    ]
