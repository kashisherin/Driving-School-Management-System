from __future__ import annotations

from datetime import date
from typing import Dict, List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.ai.progress_assistant import generate_progress_recommendation
from app.core.deps import get_current_student, require_roles
from app.db.session import get_db
from app.models import (
    Course,
    DrivingSession,
    DrivingTest,
    Evaluation,
    Instructor,
    InstructorAssignment,
    Invoice,
    Notification,
    Payment,
    Student,
    StudentProgress,
    User,
)
from app.schemas import ProfileUpdateRequest
from app.services.progress_service import SKILLS_CATALOG, recalculate_student_progress

router = APIRouter(prefix="/students", tags=["Students"])


def build_student_dashboard(db: Session, student: Student) -> dict:
    user = db.query(User).filter(User.id == student.user_id).first()
    course = db.query(Course).filter(Course.id == student.course_id).first() if student.course_id else None
    progress = db.query(StudentProgress).filter(StudentProgress.student_id == student.id).first()
    if not progress:
        progress = recalculate_student_progress(db, student.id)
        db.commit()

    assignment = (
        db.query(InstructorAssignment)
        .options(
            joinedload(InstructorAssignment.instructor).joinedload(Instructor.user),
            joinedload(InstructorAssignment.instructor).joinedload(Instructor.assigned_vehicle),
        )
        .filter(
            InstructorAssignment.student_id == student.id,
            InstructorAssignment.is_active.is_(True),
        )
        .first()
    )
    instructor = assignment.instructor if assignment else None
    vehicle = student.assigned_vehicle or (instructor.assigned_vehicle if instructor else None)

    upcoming_session = (
        db.query(DrivingSession)
        .filter(
            DrivingSession.student_id == student.id,
            DrivingSession.status == "Scheduled",
            DrivingSession.session_date >= date.today(),
        )
        .order_by(DrivingSession.session_date.asc(), DrivingSession.start_time.asc())
        .first()
    )

    test = (
        db.query(DrivingTest)
        .filter(DrivingTest.student_id == student.id)
        .order_by(DrivingTest.created_at.desc())
        .first()
    )
    days_remaining = None
    if test and test.test_date:
        days_remaining = (test.test_date - date.today()).days

    invoices = db.query(Invoice).filter(Invoice.student_id == student.id).all()
    total_fees = sum(float(i.total_amount) for i in invoices)
    amount_paid = sum(float(i.paid_amount) for i in invoices)
    outstanding = max(0.0, total_fees - amount_paid)
    if total_fees == 0:
        payment_status = "Pending"
    elif outstanding <= 0:
        payment_status = "Paid"
    elif amount_paid > 0:
        payment_status = "Partial"
    else:
        payment_status = "Unpaid"

    unread_notifications = (
        db.query(Notification)
        .filter(Notification.user_id == student.user_id, Notification.is_read.is_(False))
        .count()
    )

    remaining_classes = max(0, progress.total_classes - progress.classes_completed)

    return {
        "student": {
            "id": str(student.id),
            "name": user.full_name if user else "",
            "email": user.email if user else "",
            "phone": user.phone if user else None,
            "registration_id": student.registration_code,
            "course_category": course.licence_category if course else None,
            "course_name": course.name if course else None,
            "registration_status": student.registration_status,
            "address": student.address,
            "date_of_birth": student.date_of_birth.isoformat() if student.date_of_birth else None,
            "emergency_contact": student.emergency_contact,
            "preferred_language": user.preferred_language if user else "en",
            "preferred_time_label": student.preferred_time_label,
        },
        "instructor": (
            {
                "id": str(instructor.id),
                "name": instructor.user.full_name,
                "phone": instructor.user.phone,
                "avatar_url": instructor.user.avatar_url,
                "instructor_code": instructor.instructor_code,
                "specializations": instructor.specializations,
                "experience_years": instructor.experience_years,
            }
            if instructor and instructor.user
            else None
        ),
        "driving": {
            "allotted_time": student.preferred_time_label
            or (
                f"{upcoming_session.start_time.strftime('%H:%M')} - {upcoming_session.end_time.strftime('%H:%M')}"
                if upcoming_session
                else None
            ),
            "vehicle_name": vehicle.name if vehicle else None,
            "vehicle_registration": vehicle.registration_number if vehicle else None,
            "vehicle_category": vehicle.category if vehicle else None,
            "upcoming_lesson": (
                {
                    "id": str(upcoming_session.id),
                    "date": upcoming_session.session_date.isoformat(),
                    "start_time": upcoming_session.start_time.strftime("%H:%M"),
                    "end_time": upcoming_session.end_time.strftime("%H:%M"),
                    "topic": upcoming_session.topic,
                    "lesson_number": upcoming_session.lesson_number,
                }
                if upcoming_session
                else None
            ),
            "test_date": test.test_date.isoformat() if test and test.test_date else None,
            "test_centre": test.test_centre if test else None,
            "test_status": test.status if test else "Not Allocated",
            "days_remaining": days_remaining,
        },
        "progress": {
            "completion_percentage": progress.completion_percentage,
            "classes_completed": progress.classes_completed,
            "total_classes": progress.total_classes,
            "remaining_classes": remaining_classes,
            "latest_score": progress.latest_score,
            "overall_average": progress.overall_average,
            "test_readiness": progress.test_readiness,
            "next_milestone": progress.next_milestone,
            "weak_areas": progress.weak_areas,
        },
        "payments": {
            "total_fees": round(total_fees, 2),
            "amount_paid": round(amount_paid, 2),
            "outstanding_balance": round(outstanding, 2),
            "payment_status": payment_status,
            "currency": "INR",
        },
        "unread_notifications": unread_notifications,
    }


@router.get("/me")
def get_my_dashboard(
    student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    return build_student_dashboard(db, student)


@router.patch("/me")
def update_my_profile(
    payload: ProfileUpdateRequest,
    student: Student = Depends(get_current_student),
    current_user: User = Depends(require_roles("STUDENT")),
    db: Session = Depends(get_db),
):
    if payload.full_name:
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        current_user.phone = payload.phone.strip()
    if payload.preferred_language:
        current_user.preferred_language = payload.preferred_language.strip()
    if payload.address is not None:
        student.address = payload.address.strip()
    if payload.emergency_contact is not None:
        student.emergency_contact = payload.emergency_contact.strip()
    db.commit()
    return build_student_dashboard(db, student)


@router.get("/me/progress")
async def get_my_progress(
    student: Student = Depends(get_current_student),
    current_user: User = Depends(require_roles("STUDENT")),
    db: Session = Depends(get_db),
):
    progress = recalculate_student_progress(db, student.id)
    db.commit()

    evaluations = (
        db.query(Evaluation)
        .options(joinedload(Evaluation.scores), joinedload(Evaluation.instructor).joinedload(Instructor.user))
        .filter(Evaluation.student_id == student.id)
        .order_by(Evaluation.lesson_date.desc(), Evaluation.created_at.desc())
        .all()
    )

    skill_buckets: Dict[str, List[float]] = {s["key"]: [] for s in SKILLS_CATALOG}
    history_trend = []
    eval_items = []

    for ev in reversed(evaluations):
        history_trend.append(
            {
                "date": ev.lesson_date.isoformat(),
                "overall_score": round(ev.overall_score, 1),
            }
        )

    for ev in evaluations:
        scores_out = []
        for sc in ev.scores:
            skill_buckets.setdefault(sc.skill_key, []).append(sc.score)
            scores_out.append(
                {"skill_key": sc.skill_key, "skill_label": sc.skill_label, "score": sc.score}
            )
        eval_items.append(
            {
                "id": str(ev.id),
                "lesson_date": ev.lesson_date.isoformat(),
                "duration_minutes": ev.duration_minutes,
                "instructor_name": ev.instructor.user.full_name if ev.instructor and ev.instructor.user else "Instructor",
                "overall_score": round(ev.overall_score, 1),
                "skills_practised": ev.skills_practised,
                "mistakes_observed": ev.mistakes_observed,
                "comments": ev.comments,
                "recommended_improvement": ev.recommended_improvement,
                "lesson_completion_status": ev.lesson_completion_status,
                "scores": scores_out,
            }
        )

    skill_averages = [
        {
            "key": s["key"],
            "label": s["label"],
            "score": round(sum(skill_buckets[s["key"]]) / len(skill_buckets[s["key"]]), 1)
            if skill_buckets.get(s["key"])
            else 0.0,
            "has_data": bool(skill_buckets.get(s["key"])),
        }
        for s in SKILLS_CATALOG
    ]
    weak_areas = [s for s in skill_averages if s["has_data"] and s["score"] < 6.5]
    ai_insight = await generate_progress_recommendation(
        db, student_id=student.id, language=current_user.preferred_language
    )

    return {
        "summary": {
            "total_classes": progress.total_classes,
            "classes_completed": progress.classes_completed,
            "pending_classes": max(0, progress.total_classes - progress.classes_completed),
            "completion_percentage": progress.completion_percentage,
            "latest_score": progress.latest_score,
            "overall_average": progress.overall_average,
            "test_readiness": progress.test_readiness,
            "next_milestone": progress.next_milestone,
        },
        "skill_averages": skill_averages,
        "weak_areas": weak_areas,
        "trend": history_trend,
        "evaluations": eval_items,
        "ai_recommendation": ai_insight,
    }


@router.get("/me/schedule")
def get_my_schedule(
    student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    sessions = (
        db.query(DrivingSession)
        .options(
            joinedload(DrivingSession.instructor).joinedload(Instructor.user),
            joinedload(DrivingSession.vehicle),
        )
        .filter(DrivingSession.student_id == student.id)
        .order_by(DrivingSession.session_date.asc(), DrivingSession.start_time.asc())
        .all()
    )
    items = [
        {
            "id": str(s.id),
            "session_date": s.session_date.isoformat(),
            "start_time": s.start_time.strftime("%H:%M"),
            "end_time": s.end_time.strftime("%H:%M"),
            "duration_minutes": s.duration_minutes,
            "lesson_number": s.lesson_number,
            "topic": s.topic,
            "status": s.status,
            "notes": s.notes,
            "instructor_name": s.instructor.user.full_name if s.instructor and s.instructor.user else None,
            "vehicle_name": s.vehicle.name if s.vehicle else None,
            "vehicle_registration": s.vehicle.registration_number if s.vehicle else None,
        }
        for s in sessions
    ]
    return {"items": items, "total": len(items)}


@router.get("/me/payments")
def get_my_payments(
    student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    invoices = (
        db.query(Invoice)
        .filter(Invoice.student_id == student.id)
        .order_by(Invoice.created_at.desc())
        .all()
    )
    payments = (
        db.query(Payment)
        .filter(Payment.student_id == student.id)
        .order_by(Payment.paid_at.desc())
        .all()
    )
    total_fees = sum(float(i.total_amount) for i in invoices)
    paid_amount = sum(float(i.paid_amount) for i in invoices)
    return {
        "summary": {
            "total_fees": round(total_fees, 2),
            "amount_paid": round(paid_amount, 2),
            "outstanding_balance": round(max(0.0, total_fees - paid_amount), 2),
            "currency": "INR",
            "payment_mode": "manual",
            "online_gateway_configured": False,
        },
        "invoices": [
            {
                "id": str(i.id),
                "invoice_number": i.invoice_number,
                "description": i.description,
                "total_amount": float(i.total_amount),
                "paid_amount": float(i.paid_amount),
                "balance": max(0.0, float(i.total_amount) - float(i.paid_amount)),
                "status": i.status,
                "due_date": i.due_date.isoformat() if i.due_date else None,
                "created_at": i.created_at.isoformat(),
            }
            for i in invoices
        ],
        "payments": [
            {
                "id": str(p.id),
                "receipt_number": p.receipt_number,
                "invoice_id": str(p.invoice_id),
                "amount": float(p.amount),
                "payment_method": p.payment_method,
                "payment_type": p.payment_type,
                "transaction_reference": p.transaction_reference,
                "status": p.status,
                "paid_at": p.paid_at.isoformat(),
                "notes": p.notes,
            }
            for p in payments
        ],
    }
