from __future__ import annotations

import uuid
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_current_instructor, get_current_student, require_roles
from app.db.base import utcnow
from app.db.session import get_db
from app.models import (
    DrivingSession,
    Instructor,
    InstructorAssignment,
    InstructorLeave,
    Student,
    StudentLeave,
    TimeSlot,
    User,
)
from app.schemas import InstructorLeaveCreate, LeaveReviewRequest, SlotBookRequest, StudentLeaveCreate
from app.services.audit_service import log_audit
from app.services.notification_service import create_notification, notify_admins
from app.services.scheduling_service import (
    assign_student_to_instructor,
    atomic_book_slot,
    get_active_student_count,
    release_slot_from_session,
    suggest_replacement_instructors,
)

router = APIRouter(tags=["Leaves & Slots"])


def _serialize_student_leave(lv: StudentLeave) -> dict:
    return {
        "id": str(lv.id),
        "student_id": str(lv.student_id),
        "student_name": lv.student.user.full_name if lv.student and lv.student.user else None,
        "registration_code": lv.student.registration_code if lv.student else None,
        "session_id": str(lv.session_id),
        "leave_date": lv.leave_date.isoformat(),
        "session_time": (
            f"{lv.session.start_time.strftime('%H:%M')} - {lv.session.end_time.strftime('%H:%M')}"
            if lv.session
            else None
        ),
        "topic": lv.session.topic if lv.session else None,
        "reason": lv.reason,
        "status": lv.status,
        "admin_remarks": lv.admin_remarks,
        "released_slot_id": str(lv.released_slot_id) if lv.released_slot_id else None,
        "created_at": lv.created_at.isoformat(),
    }


@router.post("/student-leaves", status_code=status.HTTP_201_CREATED)
def request_student_leave(
    payload: StudentLeaveCreate,
    student: Student = Depends(get_current_student),
    current_user: User = Depends(require_roles("STUDENT")),
    db: Session = Depends(get_db),
):
    session_obj = (
        db.query(DrivingSession)
        .filter(DrivingSession.id == payload.session_id, DrivingSession.student_id == student.id)
        .first()
    )
    if not session_obj:
        raise HTTPException(status_code=404, detail="Scheduled driving session not found")
    if session_obj.status != "Scheduled":
        raise HTTPException(status_code=400, detail="Leave can only be requested for upcoming Scheduled sessions")

    existing = (
        db.query(StudentLeave)
        .filter(
            StudentLeave.session_id == session_obj.id,
            StudentLeave.status.in_(["Pending", "Approved"]),
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="A leave request already exists for this session")

    leave = StudentLeave(
        student_id=student.id,
        session_id=session_obj.id,
        leave_date=session_obj.session_date,
        reason=payload.reason.strip(),
        status="Pending",
    )
    db.add(leave)
    db.flush()
    notify_admins(
        db,
        event_type="student_leave_requested",
        title="Student Leave Request",
        message=f"{current_user.full_name} requested leave for {session_obj.session_date.isoformat()}.",
        entity_type="student_leave",
        entity_id=leave.id,
    )
    log_audit(
        db,
        action="STUDENT_LEAVE_REQUESTED",
        entity_type="student_leave",
        entity_id=leave.id,
        actor=current_user,
        new_value={"session_id": str(session_obj.id), "date": session_obj.session_date.isoformat()},
    )
    db.commit()
    leave = (
        db.query(StudentLeave)
        .options(joinedload(StudentLeave.student).joinedload(Student.user), joinedload(StudentLeave.session))
        .filter(StudentLeave.id == leave.id)
        .first()
    )
    return _serialize_student_leave(leave)


@router.get("/student-leaves/me")
def list_my_student_leaves(
    student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    leaves = (
        db.query(StudentLeave)
        .options(joinedload(StudentLeave.student).joinedload(Student.user), joinedload(StudentLeave.session))
        .filter(StudentLeave.student_id == student.id)
        .order_by(StudentLeave.created_at.desc())
        .all()
    )
    return {"items": [_serialize_student_leave(lv) for lv in leaves], "total": len(leaves)}


@router.patch("/student-leaves/{leave_id}/cancel")
def cancel_student_leave(
    leave_id: uuid.UUID,
    student: Student = Depends(get_current_student),
    current_user: User = Depends(require_roles("STUDENT")),
    db: Session = Depends(get_db),
):
    leave = (
        db.query(StudentLeave)
        .filter(StudentLeave.id == leave_id, StudentLeave.student_id == student.id)
        .first()
    )
    if not leave:
        raise HTTPException(status_code=404, detail="Leave request not found")
    if leave.status != "Pending":
        raise HTTPException(status_code=400, detail="Only pending leave requests can be cancelled")
    leave.status = "Cancelled"
    log_audit(
        db,
        action="STUDENT_LEAVE_CANCELLED",
        entity_type="student_leave",
        entity_id=leave.id,
        actor=current_user,
    )
    db.commit()
    return {"id": str(leave.id), "status": leave.status}


@router.patch("/admin/student-leaves/{leave_id}/review")
def review_student_leave(
    leave_id: uuid.UUID,
    payload: LeaveReviewRequest,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    leave = (
        db.query(StudentLeave)
        .options(joinedload(StudentLeave.student), joinedload(StudentLeave.session))
        .filter(StudentLeave.id == leave_id)
        .first()
    )
    if not leave:
        raise HTTPException(status_code=404, detail="Leave request not found")
    if leave.status != "Pending":
        raise HTTPException(status_code=400, detail=f"Leave request is already {leave.status}")

    leave.status = payload.decision
    leave.admin_remarks = payload.admin_remarks
    leave.reviewed_by_id = admin.id
    leave.reviewed_at = utcnow()

    notified_students = 0
    if payload.decision == "Approved":
        slot, notified_students = release_slot_from_session(db, session=leave.session, actor=admin)
        leave.released_slot_id = slot.id

    create_notification(
        db,
        user_id=leave.student.user_id,
        event_type=f"student_leave_{payload.decision.lower()}",
        title=f"Leave Request {payload.decision}",
        message=(
            f"Your leave request for {leave.leave_date.isoformat()} has been {payload.decision.lower()}."
            + (" Your training slot has been released for eligible students." if payload.decision == "Approved" else "")
        ),
        entity_type="student_leave",
        entity_id=leave.id,
    )
    log_audit(
        db,
        action="STUDENT_LEAVE_REVIEWED",
        entity_type="student_leave",
        entity_id=leave.id,
        actor=admin,
        new_value={"decision": payload.decision, "released_slot_id": str(leave.released_slot_id) if leave.released_slot_id else None},
    )
    db.commit()
    return {
        "id": str(leave.id),
        "status": leave.status,
        "released_slot_id": str(leave.released_slot_id) if leave.released_slot_id else None,
        "eligible_students_notified": notified_students,
    }


# --- Slots ---
@router.get("/slots/available")
def list_available_slots(
    category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    q = (
        db.query(TimeSlot)
        .options(
            joinedload(TimeSlot.instructor).joinedload(Instructor.user),
            joinedload(TimeSlot.vehicle),
        )
        .filter(TimeSlot.status == "Available", TimeSlot.slot_date >= date.today())
    )
    if category:
        q = q.filter(TimeSlot.vehicle_category.ilike(f"%{category}%"))
    slots = q.order_by(TimeSlot.slot_date.asc(), TimeSlot.start_time.asc()).all()
    return {
        "items": [
            {
                "id": str(s.id),
                "slot_date": s.slot_date.isoformat(),
                "start_time": s.start_time.strftime("%H:%M"),
                "end_time": s.end_time.strftime("%H:%M"),
                "instructor_name": s.instructor.user.full_name if s.instructor and s.instructor.user else None,
                "vehicle_name": s.vehicle.name if s.vehicle else None,
                "vehicle_registration": s.vehicle.registration_number if s.vehicle else None,
                "vehicle_category": s.vehicle_category,
                "is_released_slot": s.is_released_slot,
                "status": s.status,
            }
            for s in slots
        ],
        "total": len(slots),
    }


@router.post("/slots/book", status_code=status.HTTP_201_CREATED)
def book_slot(
    payload: SlotBookRequest,
    student: Student = Depends(get_current_student),
    current_user: User = Depends(require_roles("STUDENT")),
    db: Session = Depends(get_db),
):
    booking, session_obj = atomic_book_slot(
        db, slot_id=payload.time_slot_id, student=student, actor=current_user
    )
    return {
        "booking_id": str(booking.id),
        "session_id": str(session_obj.id),
        "time_slot_id": str(booking.time_slot_id),
        "session_date": session_obj.session_date.isoformat(),
        "start_time": session_obj.start_time.strftime("%H:%M"),
        "end_time": session_obj.end_time.strftime("%H:%M"),
        "status": booking.status,
    }


# --- Instructor Leaves ---
@router.post("/instructor-leaves", status_code=status.HTTP_201_CREATED)
def apply_instructor_leave(
    payload: InstructorLeaveCreate,
    instructor: Instructor = Depends(get_current_instructor),
    current_user: User = Depends(require_roles("INSTRUCTOR")),
    db: Session = Depends(get_db),
):
    if payload.end_date < payload.start_date:
        raise HTTPException(status_code=400, detail="End date must be on or after start date")

    affected_count = get_active_student_count(db, instructor.id)
    suggestions = suggest_replacement_instructors(
        db,
        leaving_instructor_id=instructor.id,
        start_date=payload.start_date,
        end_date=payload.end_date,
    )
    best = next((s for s in suggestions if s["can_absorb_all"]), None)
    conflict_note = None
    if affected_count > 0 and not best:
        conflict_note = (
            f"Scheduling conflict: No single replacement instructor currently has capacity "
            f"to absorb all {affected_count} affected students while respecting the 5-student limit."
        )

    leave = InstructorLeave(
        instructor_id=instructor.id,
        start_date=payload.start_date,
        end_date=payload.end_date,
        reason=payload.reason.strip(),
        status="Pending",
        affected_student_count=affected_count,
        suggested_replacement_id=uuid.UUID(best["instructor_id"]) if best else None,
        conflict_note=conflict_note,
    )
    db.add(leave)
    db.flush()
    notify_admins(
        db,
        event_type="instructor_leave_requested",
        title="Instructor Leave Request",
        message=(
            f"{current_user.full_name} requested leave ({payload.start_date} to {payload.end_date}). "
            f"{affected_count} student(s) affected."
        ),
        entity_type="instructor_leave",
        entity_id=leave.id,
    )
    log_audit(
        db,
        action="INSTRUCTOR_LEAVE_REQUESTED",
        entity_type="instructor_leave",
        entity_id=leave.id,
        actor=current_user,
        new_value={"start_date": payload.start_date.isoformat(), "end_date": payload.end_date.isoformat()},
    )
    db.commit()
    return {
        "id": str(leave.id),
        "status": leave.status,
        "affected_student_count": affected_count,
        "suggested_replacements": suggestions,
        "conflict_note": conflict_note,
    }


@router.get("/instructor-leaves/me")
def list_my_instructor_leaves(
    instructor: Instructor = Depends(get_current_instructor),
    db: Session = Depends(get_db),
):
    leaves = (
        db.query(InstructorLeave)
        .filter(InstructorLeave.instructor_id == instructor.id)
        .order_by(InstructorLeave.created_at.desc())
        .all()
    )
    return {
        "items": [
            {
                "id": str(lv.id),
                "start_date": lv.start_date.isoformat(),
                "end_date": lv.end_date.isoformat(),
                "reason": lv.reason,
                "status": lv.status,
                "affected_student_count": lv.affected_student_count,
                "conflict_note": lv.conflict_note,
                "created_at": lv.created_at.isoformat(),
            }
            for lv in leaves
        ],
        "total": len(leaves),
    }


@router.patch("/admin/instructor-leaves/{leave_id}/review")
def review_instructor_leave(
    leave_id: uuid.UUID,
    payload: LeaveReviewRequest,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    leave = (
        db.query(InstructorLeave)
        .options(joinedload(InstructorLeave.instructor).joinedload(Instructor.user))
        .filter(InstructorLeave.id == leave_id)
        .first()
    )
    if not leave:
        raise HTTPException(status_code=404, detail="Instructor leave request not found")
    if leave.status != "Pending":
        raise HTTPException(status_code=400, detail=f"Leave request is already {leave.status}")

    leave.status = payload.decision
    leave.reviewed_by_id = admin.id
    leave.reviewed_at = utcnow()
    reassigned_students = 0
    reassigned_sessions = 0

    if payload.decision == "Approved":
        leave.instructor.availability_status = "On Leave"
        affected_assignments = (
            db.query(InstructorAssignment)
            .options(joinedload(InstructorAssignment.student))
            .filter(
                InstructorAssignment.instructor_id == leave.instructor_id,
                InstructorAssignment.is_active.is_(True),
            )
            .all()
        )
        affected_sessions = (
            db.query(DrivingSession)
            .filter(
                DrivingSession.instructor_id == leave.instructor_id,
                DrivingSession.status == "Scheduled",
                DrivingSession.session_date >= leave.start_date,
                DrivingSession.session_date <= leave.end_date,
            )
            .all()
        )

        replacement_id = payload.replacement_instructor_id or leave.suggested_replacement_id
        if replacement_id and affected_assignments:
            rep = (
                db.query(Instructor)
                .options(joinedload(Instructor.user))
                .filter(Instructor.id == replacement_id)
                .first()
            )
            if not rep:
                raise HTTPException(status_code=404, detail="Replacement instructor not found")
            available_slots = rep.max_students - get_active_student_count(db, rep.id)
            if available_slots < len(affected_assignments):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"Replacement instructor {rep.user.full_name} only has {max(0, available_slots)} "
                        f"open seat(s), cannot reassign {len(affected_assignments)} students without exceeding 5-student policy."
                    ),
                )
            leave.approved_replacement_id = rep.id
            for a in affected_assignments:
                assign_student_to_instructor(
                    db,
                    student_id=a.student_id,
                    instructor_id=rep.id,
                    actor=admin,
                    reason=f"Cover for instructor leave ({leave.start_date} to {leave.end_date})",
                )
                reassigned_students += 1
            for sess in affected_sessions:
                sess.instructor_id = rep.id
                reassigned_sessions += 1
                create_notification(
                    db,
                    user_id=sess.student.user_id,
                    event_type="session_changed",
                    title="Instructor Cover Arranged",
                    message=(
                        f"Your lesson on {sess.session_date.isoformat()} ({sess.start_time.strftime('%H:%M')}) "
                        f"will be conducted by {rep.user.full_name}."
                    ),
                    entity_type="driving_session",
                    entity_id=sess.id,
                )
        elif affected_sessions and not replacement_id:
            leave.conflict_note = (
                f"Leave approved with {len(affected_sessions)} session(s) pending manual reassignment. "
                "No classes were dropped."
            )

    create_notification(
        db,
        user_id=leave.instructor.user_id,
        event_type=f"instructor_leave_{payload.decision.lower()}",
        title=f"Leave Request {payload.decision}",
        message=f"Your leave request ({leave.start_date} to {leave.end_date}) has been {payload.decision.lower()}.",
        entity_type="instructor_leave",
        entity_id=leave.id,
    )
    log_audit(
        db,
        action="INSTRUCTOR_LEAVE_REVIEWED",
        entity_type="instructor_leave",
        entity_id=leave.id,
        actor=admin,
        new_value={
            "decision": payload.decision,
            "reassigned_students": reassigned_students,
            "reassigned_sessions": reassigned_sessions,
        },
    )
    db.commit()
    return {
        "id": str(leave.id),
        "status": leave.status,
        "reassigned_students": reassigned_students,
        "reassigned_sessions": reassigned_sessions,
        "conflict_note": leave.conflict_note,
    }
