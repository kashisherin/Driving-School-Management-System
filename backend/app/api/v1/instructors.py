from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_current_instructor, require_roles
from app.db.base import utcnow
from app.db.session import get_db
from app.models import (
    Attendance,
    Course,
    DrivingSession,
    DrivingTest,
    Evaluation,
    Instructor,
    InstructorAssignment,
    InstructorLeave,
    Notification,
    Student,
    StudentProgress,
    User,
    Vehicle,
    VehicleMaintenance,
)
from app.schemas import MaintenanceReportCreate, ProfileUpdateRequest, SessionCompleteRequest
from app.services.audit_service import log_audit
from app.services.notification_service import create_notification, notify_admins
from app.services.progress_service import recalculate_student_progress
from app.services.scheduling_service import get_active_student_count

router = APIRouter(prefix="/instructors", tags=["Instructors"])


def _verify_student_assigned(db: Session, instructor_id: uuid.UUID, student_id: uuid.UUID) -> Student:
    assignment = (
        db.query(InstructorAssignment)
        .filter(
            InstructorAssignment.instructor_id == instructor_id,
            InstructorAssignment.student_id == student_id,
            InstructorAssignment.is_active.is_(True),
        )
        .first()
    )
    if not assignment:
        raise HTTPException(
            status_code=403,
            detail="You can only access students currently assigned to you.",
        )
    student = db.query(Student).options(joinedload(Student.user)).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return student


@router.get("/me")
def get_instructor_dashboard(
    instructor: Instructor = Depends(get_current_instructor),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == instructor.user_id).first()
    vehicle = db.query(Vehicle).filter(Vehicle.id == instructor.assigned_vehicle_id).first() if instructor.assigned_vehicle_id else None

    active_assignments = (
        db.query(InstructorAssignment)
        .filter(
            InstructorAssignment.instructor_id == instructor.id,
            InstructorAssignment.is_active.is_(True),
        )
        .all()
    )
    student_ids = [a.student_id for a in active_assignments]

    today = date.today()
    todays_sessions = (
        db.query(DrivingSession)
        .options(joinedload(DrivingSession.student).joinedload(Student.user), joinedload(DrivingSession.vehicle))
        .filter(
            DrivingSession.instructor_id == instructor.id,
            DrivingSession.session_date == today,
        )
        .order_by(DrivingSession.start_time.asc())
        .all()
    )
    upcoming_sessions = (
        db.query(DrivingSession)
        .options(joinedload(DrivingSession.student).joinedload(Student.user), joinedload(DrivingSession.vehicle))
        .filter(
            DrivingSession.instructor_id == instructor.id,
            DrivingSession.status == "Scheduled",
            DrivingSession.session_date >= today,
        )
        .order_by(DrivingSession.session_date.asc(), DrivingSession.start_time.asc())
        .limit(8)
        .all()
    )
    completed_count = (
        db.query(DrivingSession)
        .filter(DrivingSession.instructor_id == instructor.id, DrivingSession.status == "Completed")
        .count()
    )
    evaluated_session_ids = {
        r[0]
        for r in db.query(Evaluation.session_id)
        .filter(Evaluation.instructor_id == instructor.id, Evaluation.session_id.isnot(None))
        .all()
    }
    pending_evals = (
        db.query(DrivingSession)
        .filter(
            DrivingSession.instructor_id == instructor.id,
            DrivingSession.status == "Completed",
            ~DrivingSession.id.in_(evaluated_session_ids) if evaluated_session_ids else True,
        )
        .count()
    )
    approaching_tests = (
        db.query(DrivingTest)
        .filter(
            DrivingTest.student_id.in_(student_ids) if student_ids else False,
            DrivingTest.test_date.isnot(None),
            DrivingTest.test_date >= today,
            DrivingTest.status == "Scheduled",
        )
        .count()
        if student_ids
        else 0
    )
    active_leave = (
        db.query(InstructorLeave)
        .filter(
            InstructorLeave.instructor_id == instructor.id,
            InstructorLeave.status.in_(["Pending", "Approved"]),
            InstructorLeave.end_date >= today,
        )
        .order_by(InstructorLeave.start_date.asc())
        .first()
    )
    unread = (
        db.query(Notification)
        .filter(Notification.user_id == instructor.user_id, Notification.is_read.is_(False))
        .count()
    )

    return {
        "instructor": {
            "id": str(instructor.id),
            "instructor_code": instructor.instructor_code,
            "name": user.full_name if user else "",
            "email": user.email if user else "",
            "phone": user.phone if user else None,
            "licence_number": instructor.licence_number,
            "qualifications": instructor.qualifications,
            "experience_years": instructor.experience_years,
            "specializations": instructor.specializations,
            "availability_status": instructor.availability_status,
            "is_accessibility_certified": instructor.is_accessibility_certified,
            "preferred_language": user.preferred_language if user else "en",
        },
        "capacity": {
            "active_students": len(active_assignments),
            "max_students": instructor.max_students,
            "label": f"{len(active_assignments)}/{instructor.max_students}",
        },
        "stats": {
            "total_assigned_students": len(active_assignments),
            "todays_classes": len(todays_sessions),
            "completed_classes": completed_count,
            "pending_evaluations": pending_evals,
            "approaching_tests": approaching_tests,
            "leave_status": active_leave.status if active_leave else "Active",
        },
        "assigned_vehicle": (
            {
                "id": str(vehicle.id),
                "name": vehicle.name,
                "registration_number": vehicle.registration_number,
                "category": vehicle.category,
                "status": vehicle.status,
                "next_service_date": vehicle.next_service_date.isoformat() if vehicle.next_service_date else None,
                "insurance_expiry": vehicle.insurance_expiry.isoformat() if vehicle.insurance_expiry else None,
                "fitness_expiry": vehicle.fitness_expiry.isoformat() if vehicle.fitness_expiry else None,
                "pollution_expiry": vehicle.pollution_expiry.isoformat() if vehicle.pollution_expiry else None,
            }
            if vehicle
            else None
        ),
        "upcoming_schedule": [
            {
                "id": str(s.id),
                "session_date": s.session_date.isoformat(),
                "start_time": s.start_time.strftime("%H:%M"),
                "end_time": s.end_time.strftime("%H:%M"),
                "student_id": str(s.student_id),
                "student_name": s.student.user.full_name if s.student and s.student.user else None,
                "topic": s.topic,
                "vehicle_name": s.vehicle.name if s.vehicle else None,
                "status": s.status,
            }
            for s in upcoming_sessions
        ],
        "unread_notifications": unread,
    }


@router.patch("/me")
def update_instructor_profile(
    payload: ProfileUpdateRequest,
    instructor: Instructor = Depends(get_current_instructor),
    current_user: User = Depends(require_roles("INSTRUCTOR")),
    db: Session = Depends(get_db),
):
    if payload.full_name:
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        current_user.phone = payload.phone.strip()
    if payload.preferred_language:
        current_user.preferred_language = payload.preferred_language.strip()
    db.commit()
    return {"message": "Profile updated"}


@router.get("/me/students")
def list_assigned_students(
    instructor: Instructor = Depends(get_current_instructor),
    db: Session = Depends(get_db),
):
    assignments = (
        db.query(InstructorAssignment)
        .options(
            joinedload(InstructorAssignment.student).joinedload(Student.user),
            joinedload(InstructorAssignment.student).joinedload(Student.course),
            joinedload(InstructorAssignment.student).joinedload(Student.assigned_vehicle),
            joinedload(InstructorAssignment.student).joinedload(Student.progress),
        )
        .filter(
            InstructorAssignment.instructor_id == instructor.id,
            InstructorAssignment.is_active.is_(True),
        )
        .all()
    )

    items = []
    for a in assignments:
        st = a.student
        if not st:
            continue
        prog = st.progress or recalculate_student_progress(db, st.id)
        test = (
            db.query(DrivingTest)
            .filter(DrivingTest.student_id == st.id)
            .order_by(DrivingTest.created_at.desc())
            .first()
        )
        items.append(
            {
                "id": str(st.id),
                "name": st.user.full_name if st.user else "",
                "phone": st.user.phone if st.user else None,
                "email": st.user.email if st.user else None,
                "registration_id": st.registration_code,
                "course_name": st.course.name if st.course else None,
                "course_category": st.course.licence_category if st.course else None,
                "training_time": st.preferred_time_label,
                "vehicle_name": st.assigned_vehicle.name if st.assigned_vehicle else None,
                "vehicle_registration": st.assigned_vehicle.registration_number if st.assigned_vehicle else None,
                "completed_lessons": prog.classes_completed,
                "total_lessons": prog.total_classes,
                "remaining_lessons": max(0, prog.total_classes - prog.classes_completed),
                "overall_score": prog.overall_average,
                "latest_score": prog.latest_score,
                "test_date": test.test_date.isoformat() if test and test.test_date else None,
                "test_readiness": prog.test_readiness,
            }
        )
    db.commit()
    return {
        "items": items,
        "capacity": {
            "active": len(items),
            "max": instructor.max_students,
            "label": f"{len(items)}/{instructor.max_students}",
        },
    }


@router.get("/me/students/{student_id}")
def get_assigned_student_detail(
    student_id: uuid.UUID,
    instructor: Instructor = Depends(get_current_instructor),
    db: Session = Depends(get_db),
):
    student = _verify_student_assigned(db, instructor.id, student_id)
    course = db.query(Course).filter(Course.id == student.course_id).first() if student.course_id else None
    progress = db.query(StudentProgress).filter(StudentProgress.student_id == student.id).first()
    sessions = (
        db.query(DrivingSession)
        .filter(DrivingSession.student_id == student.id)
        .order_by(DrivingSession.session_date.desc())
        .limit(20)
        .all()
    )
    evals = (
        db.query(Evaluation)
        .options(joinedload(Evaluation.scores))
        .filter(Evaluation.student_id == student.id)
        .order_by(Evaluation.lesson_date.desc())
        .limit(15)
        .all()
    )
    test = (
        db.query(DrivingTest)
        .filter(DrivingTest.student_id == student.id)
        .order_by(DrivingTest.created_at.desc())
        .first()
    )
    return {
        "student": {
            "id": str(student.id),
            "name": student.user.full_name if student.user else "",
            "phone": student.user.phone if student.user else None,
            "email": student.user.email if student.user else None,
            "registration_code": student.registration_code,
            "course_name": course.name if course else None,
            "preferred_time_label": student.preferred_time_label,
        },
        "progress": {
            "classes_completed": progress.classes_completed if progress else 0,
            "total_classes": progress.total_classes if progress else 0,
            "overall_average": progress.overall_average if progress else None,
            "test_readiness": progress.test_readiness if progress else "Needs More Practice",
            "weak_areas": progress.weak_areas if progress else None,
        },
        "test_date": test.test_date.isoformat() if test and test.test_date else None,
        "sessions": [
            {
                "id": str(s.id),
                "session_date": s.session_date.isoformat(),
                "start_time": s.start_time.strftime("%H:%M"),
                "end_time": s.end_time.strftime("%H:%M"),
                "topic": s.topic,
                "status": s.status,
            }
            for s in sessions
        ],
        "evaluations": [
            {
                "id": str(e.id),
                "lesson_date": e.lesson_date.isoformat(),
                "overall_score": e.overall_score,
                "comments": e.comments,
                "mistakes_observed": e.mistakes_observed,
                "recommended_improvement": e.recommended_improvement,
                "scores": [
                    {"skill_key": sc.skill_key, "skill_label": sc.skill_label, "score": sc.score}
                    for sc in e.scores
                ],
            }
            for e in evals
        ],
    }


@router.get("/me/schedule")
def get_instructor_schedule(
    instructor: Instructor = Depends(get_current_instructor),
    db: Session = Depends(get_db),
):
    sessions = (
        db.query(DrivingSession)
        .options(
            joinedload(DrivingSession.student).joinedload(Student.user),
            joinedload(DrivingSession.vehicle),
        )
        .filter(DrivingSession.instructor_id == instructor.id)
        .order_by(DrivingSession.session_date.asc(), DrivingSession.start_time.asc())
        .all()
    )
    return {
        "items": [
            {
                "id": str(s.id),
                "session_date": s.session_date.isoformat(),
                "start_time": s.start_time.strftime("%H:%M"),
                "end_time": s.end_time.strftime("%H:%M"),
                "duration_minutes": s.duration_minutes,
                "lesson_number": s.lesson_number,
                "topic": s.topic,
                "status": s.status,
                "student_id": str(s.student_id),
                "student_name": s.student.user.full_name if s.student and s.student.user else None,
                "vehicle_name": s.vehicle.name if s.vehicle else None,
                "vehicle_registration": s.vehicle.registration_number if s.vehicle else None,
            }
            for s in sessions
        ],
        "total": len(sessions),
    }


@router.patch("/me/sessions/{session_id}/complete")
def complete_session(
    session_id: uuid.UUID,
    payload: SessionCompleteRequest,
    instructor: Instructor = Depends(get_current_instructor),
    current_user: User = Depends(require_roles("INSTRUCTOR")),
    db: Session = Depends(get_db),
):
    session_obj = (
        db.query(DrivingSession)
        .options(joinedload(DrivingSession.student))
        .filter(DrivingSession.id == session_id, DrivingSession.instructor_id == instructor.id)
        .first()
    )
    if not session_obj:
        raise HTTPException(status_code=404, detail="Driving session not found or unauthorized")

    session_obj.status = payload.status
    if payload.notes:
        session_obj.notes = payload.notes
    if payload.status == "Completed":
        session_obj.completed_at = utcnow()

    att = (
        db.query(Attendance)
        .filter(Attendance.session_id == session_obj.id, Attendance.student_id == session_obj.student_id)
        .first()
    )
    if not att:
        att = Attendance(
            session_id=session_obj.id,
            student_id=session_obj.student_id,
            marked_by_id=current_user.id,
            status=payload.attendance_status,
            remarks=payload.notes,
            marked_at=utcnow(),
        )
        db.add(att)
    else:
        att.status = payload.attendance_status
        att.remarks = payload.notes
        att.marked_at = utcnow()

    recalculate_student_progress(db, session_obj.student_id)
    create_notification(
        db,
        user_id=session_obj.student.user_id,
        event_type="session_completed",
        title=f"Driving Session {payload.status}",
        message=f"Lesson on {session_obj.session_date.isoformat()} marked {payload.status} (Attendance: {payload.attendance_status}).",
        entity_type="driving_session",
        entity_id=session_obj.id,
    )
    log_audit(
        db,
        action="SESSION_UPDATED",
        entity_type="driving_session",
        entity_id=session_obj.id,
        actor=current_user,
        new_value={"status": payload.status, "attendance": payload.attendance_status},
    )
    db.commit()
    return {"id": str(session_obj.id), "status": session_obj.status, "attendance": payload.attendance_status}


@router.get("/me/vehicle-reports")
def list_my_vehicle_reports(
    instructor: Instructor = Depends(get_current_instructor),
    db: Session = Depends(get_db),
):
    if not instructor.assigned_vehicle_id:
        return {"vehicle": None, "reports": []}
    vehicle = db.query(Vehicle).filter(Vehicle.id == instructor.assigned_vehicle_id).first()
    reports = (
        db.query(VehicleMaintenance)
        .filter(VehicleMaintenance.vehicle_id == instructor.assigned_vehicle_id)
        .order_by(VehicleMaintenance.created_at.desc())
        .all()
    )
    return {
        "vehicle": (
            {
                "id": str(vehicle.id),
                "name": vehicle.name,
                "registration_number": vehicle.registration_number,
                "category": vehicle.category,
                "fuel_type": vehicle.fuel_type,
                "status": vehicle.status,
                "odometer_km": vehicle.odometer_km,
                "insurance_expiry": vehicle.insurance_expiry.isoformat() if vehicle.insurance_expiry else None,
                "fitness_expiry": vehicle.fitness_expiry.isoformat() if vehicle.fitness_expiry else None,
                "pollution_expiry": vehicle.pollution_expiry.isoformat() if vehicle.pollution_expiry else None,
                "next_service_date": vehicle.next_service_date.isoformat() if vehicle.next_service_date else None,
            }
            if vehicle
            else None
        ),
        "reports": [
            {
                "id": str(r.id),
                "report_type": r.report_type,
                "title": r.title,
                "description": r.description,
                "severity": r.severity,
                "cost": float(r.cost) if r.cost is not None else None,
                "fuel_liters": float(r.fuel_liters) if r.fuel_liters is not None else None,
                "service_date": r.service_date.isoformat(),
                "status": r.status,
            }
            for r in reports
        ],
    }


@router.post("/me/vehicle-reports", status_code=201)
def submit_vehicle_report(
    payload: MaintenanceReportCreate,
    instructor: Instructor = Depends(get_current_instructor),
    current_user: User = Depends(require_roles("INSTRUCTOR")),
    db: Session = Depends(get_db),
):
    if not instructor.assigned_vehicle_id:
        raise HTTPException(status_code=400, detail="No vehicle is currently assigned to you")

    report = VehicleMaintenance(
        vehicle_id=instructor.assigned_vehicle_id,
        reported_by_id=current_user.id,
        report_type=payload.report_type,
        title=payload.title.strip(),
        description=payload.description,
        severity=payload.severity,
        cost=payload.cost,
        fuel_liters=payload.fuel_liters,
        service_date=payload.service_date or date.today(),
        status="Open",
    )
    db.add(report)
    if payload.report_type == "Defect" and payload.severity in ("High", "Critical"):
        vehicle = db.query(Vehicle).filter(Vehicle.id == instructor.assigned_vehicle_id).first()
        if vehicle:
            vehicle.status = "Maintenance"
    db.flush()
    notify_admins(
        db,
        event_type="vehicle_report_submitted",
        title=f"Vehicle {payload.report_type} Report ({payload.severity})",
        message=f"{current_user.full_name} reported: {payload.title}.",
        entity_type="vehicle_maintenance",
        entity_id=report.id,
    )
    db.commit()
    return {"id": str(report.id), "status": report.status, "report_type": report.report_type}
