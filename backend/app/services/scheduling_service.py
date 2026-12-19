from __future__ import annotations

import uuid
from datetime import date, time
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import and_, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.db.base import utcnow
from app.models import (
    Course,
    DrivingSession,
    Instructor,
    InstructorAssignment,
    InstructorLeave,
    SlotBooking,
    Student,
    TimeSlot,
    User,
    Vehicle,
)
from app.services.audit_service import log_audit
from app.services.notification_service import create_notification, notify_users
from app.services.progress_service import recalculate_student_progress


def get_active_student_count(db: Session, instructor_id: uuid.UUID) -> int:
    return (
        db.query(InstructorAssignment)
        .filter(
            InstructorAssignment.instructor_id == instructor_id,
            InstructorAssignment.is_active.is_(True),
        )
        .count()
    )


def assign_student_to_instructor(
    db: Session,
    *,
    student_id: uuid.UUID,
    instructor_id: uuid.UUID,
    actor: Optional[User] = None,
    reason: str = "Admin allocation",
) -> InstructorAssignment:
    student = db.query(Student).filter(Student.id == student_id, Student.deleted_at.is_(None)).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    instructor = (
        db.query(Instructor)
        .options(joinedload(Instructor.user))
        .filter(Instructor.id == instructor_id, Instructor.deleted_at.is_(None))
        .first()
    )
    if not instructor:
        raise HTTPException(status_code=404, detail="Instructor not found")
    if not instructor.user.is_active:
        raise HTTPException(status_code=400, detail="Instructor account is inactive")

    # Check existing active assignment
    current_assignment = (
        db.query(InstructorAssignment)
        .filter(
            InstructorAssignment.student_id == student_id,
            InstructorAssignment.is_active.is_(True),
        )
        .first()
    )
    if current_assignment and current_assignment.instructor_id == instructor_id:
        return current_assignment

    max_allowed = min(instructor.max_students, settings.MAX_STUDENTS_PER_INSTRUCTOR)
    active_count = get_active_student_count(db, instructor_id)
    if active_count >= max_allowed:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Instructor {instructor.user.full_name} has reached maximum capacity ({active_count}/{max_allowed} active students).",
        )

    prev_instructor_id = None
    if current_assignment:
        prev_instructor_id = str(current_assignment.instructor_id)
        current_assignment.is_active = None  # NULL allows multiple historical rows under UNIQUE(student_id, is_active)
        current_assignment.unassigned_at = utcnow()
        db.flush()

    assignment = InstructorAssignment(
        student_id=student_id,
        instructor_id=instructor_id,
        assigned_by_id=actor.id if actor else None,
        assigned_at=utcnow(),
        is_active=True,
        reason=reason,
    )
    db.add(assignment)
    db.flush()

    create_notification(
        db,
        user_id=student.user_id,
        event_type="instructor_assigned",
        title="Instructor Assigned",
        message=f"{instructor.user.full_name} has been assigned as your driving instructor.",
        entity_type="instructor_assignment",
        entity_id=assignment.id,
    )
    create_notification(
        db,
        user_id=instructor.user_id,
        event_type="student_assigned",
        title="New Student Assigned",
        message=f"A student ({student.registration_code}) has been assigned to you ({active_count + 1}/{max_allowed}).",
        entity_type="instructor_assignment",
        entity_id=assignment.id,
    )
    log_audit(
        db,
        action="INSTRUCTOR_ASSIGNED",
        entity_type="instructor_assignment",
        entity_id=assignment.id,
        actor=actor,
        previous_value={"instructor_id": prev_instructor_id},
        new_value={"student_id": str(student_id), "instructor_id": str(instructor_id), "reason": reason},
    )
    return assignment


def _times_overlap(s1: time, e1: time, s2: time, e2: time) -> bool:
    return s1 < e2 and s2 < e1


def detect_scheduling_conflicts(
    db: Session,
    *,
    student_id: uuid.UUID,
    instructor_id: uuid.UUID,
    vehicle_id: Optional[uuid.UUID],
    session_date: date,
    start_time: time,
    end_time: time,
    exclude_session_id: Optional[uuid.UUID] = None,
) -> List[str]:
    conflicts: List[str] = []
    if start_time >= end_time:
        conflicts.append("Session end time must be after start time.")
        return conflicts

    student = db.query(Student).options(joinedload(Student.course)).filter(Student.id == student_id).first()
    if not student:
        conflicts.append("Student record not found.")
        return conflicts

    instructor = db.query(Instructor).filter(Instructor.id == instructor_id).first()
    if not instructor:
        conflicts.append("Instructor record not found.")
        return conflicts

    # Check approved instructor leave
    leave = (
        db.query(InstructorLeave)
        .filter(
            InstructorLeave.instructor_id == instructor_id,
            InstructorLeave.status == "Approved",
            InstructorLeave.start_date <= session_date,
            InstructorLeave.end_date >= session_date,
        )
        .first()
    )
    if leave:
        conflicts.append(f"Instructor is on approved leave on {session_date.isoformat()}.")

    # Check instructor capacity (if student not already assigned to this instructor)
    already_assigned = (
        db.query(InstructorAssignment)
        .filter(
            InstructorAssignment.student_id == student_id,
            InstructorAssignment.instructor_id == instructor_id,
            InstructorAssignment.is_active.is_(True),
        )
        .first()
    )
    if not already_assigned:
        max_allowed = min(instructor.max_students, settings.MAX_STUDENTS_PER_INSTRUCTOR)
        if get_active_student_count(db, instructor_id) >= max_allowed:
            conflicts.append(f"Instructor has reached max student allocation ({max_allowed}/{max_allowed}).")

    # Check existing sessions on that date
    q = db.query(DrivingSession).filter(
        DrivingSession.session_date == session_date,
        DrivingSession.status.in_(["Scheduled", "In Progress"]),
    )
    if exclude_session_id:
        q = q.filter(DrivingSession.id != exclude_session_id)
    same_day = q.filter(
        or_(
            DrivingSession.student_id == student_id,
            DrivingSession.instructor_id == instructor_id,
            and_(vehicle_id is not None, DrivingSession.vehicle_id == vehicle_id),
        )
    ).all()

    for existing in same_day:
        if _times_overlap(start_time, end_time, existing.start_time, existing.end_time):
            if existing.student_id == student_id:
                conflicts.append(
                    f"Student already has a session from {existing.start_time.strftime('%H:%M')} to {existing.end_time.strftime('%H:%M')}."
                )
            if existing.instructor_id == instructor_id:
                conflicts.append(
                    f"Instructor already has a session from {existing.start_time.strftime('%H:%M')} to {existing.end_time.strftime('%H:%M')}."
                )
            if vehicle_id and existing.vehicle_id == vehicle_id:
                conflicts.append(
                    f"Vehicle is already booked from {existing.start_time.strftime('%H:%M')} to {existing.end_time.strftime('%H:%M')}."
                )

    if vehicle_id:
        vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id, Vehicle.deleted_at.is_(None)).first()
        if not vehicle:
            conflicts.append("Selected vehicle does not exist.")
        else:
            if vehicle.status in ("Maintenance", "Unavailable"):
                conflicts.append(f"Vehicle {vehicle.registration_number} is currently {vehicle.status}.")
            if student.course and vehicle.category != student.course.vehicle_category_required:
                # Allow exact category or compatible LMV wording
                if vehicle.category.lower() != student.course.vehicle_category_required.lower():
                    conflicts.append(
                        f"Vehicle category ({vehicle.category}) is incompatible with course requirement ({student.course.vehicle_category_required})."
                    )

    return conflicts


def suggest_replacement_instructors(
    db: Session,
    *,
    leaving_instructor_id: uuid.UUID,
    start_date: date,
    end_date: date,
    vehicle_category: Optional[str] = None,
) -> List[Dict[str, Any]]:
    candidates = (
        db.query(Instructor)
        .options(joinedload(Instructor.user), joinedload(Instructor.assigned_vehicle))
        .filter(
            Instructor.id != leaving_instructor_id,
            Instructor.deleted_at.is_(None),
            Instructor.availability_status.in_(["Available", "Active"]),
        )
        .all()
    )
    affected_count = get_active_student_count(db, leaving_instructor_id)
    suggestions: List[Dict[str, Any]] = []

    for inst in candidates:
        if not inst.user or not inst.user.is_active:
            continue
        overlapping_leave = (
            db.query(InstructorLeave)
            .filter(
                InstructorLeave.instructor_id == inst.id,
                InstructorLeave.status == "Approved",
                InstructorLeave.start_date <= end_date,
                InstructorLeave.end_date >= start_date,
            )
            .first()
        )
        if overlapping_leave:
            continue
        max_allowed = min(inst.max_students, settings.MAX_STUDENTS_PER_INSTRUCTOR)
        current_count = get_active_student_count(db, inst.id)
        remaining_capacity = max(0, max_allowed - current_count)
        vehicle_compatible = True
        if vehicle_category and inst.assigned_vehicle:
            vehicle_compatible = (
                inst.assigned_vehicle.category.lower() == vehicle_category.lower()
                and inst.assigned_vehicle.status not in ("Maintenance", "Unavailable")
            )
        suggestions.append(
            {
                "instructor_id": str(inst.id),
                "name": inst.user.full_name,
                "instructor_code": inst.instructor_code,
                "current_students": current_count,
                "max_students": max_allowed,
                "remaining_capacity": remaining_capacity,
                "can_absorb_all": remaining_capacity >= affected_count,
                "vehicle_compatible": vehicle_compatible,
                "assigned_vehicle": inst.assigned_vehicle.name if inst.assigned_vehicle else None,
            }
        )

    suggestions.sort(
        key=lambda x: (x["vehicle_compatible"], x["can_absorb_all"], x["remaining_capacity"]),
        reverse=True,
    )
    return suggestions


def release_slot_from_session(
    db: Session,
    *,
    session: DrivingSession,
    actor: Optional[User] = None,
) -> Tuple[TimeSlot, int]:
    """Marks the session cancelled and releases its time slot, notifying eligible students."""
    session.status = "Cancelled"
    session.notes = (session.notes or "") + " [Released via approved student leave]"

    slot: Optional[TimeSlot] = None
    if session.time_slot_id:
        slot = db.query(TimeSlot).filter(TimeSlot.id == session.time_slot_id).first()

    if slot:
        slot.status = "Available"
        slot.is_released_slot = True
        slot.released_from_session_id = session.id
    else:
        existing_slot = (
            db.query(TimeSlot)
            .filter(
                TimeSlot.instructor_id == session.instructor_id,
                TimeSlot.slot_date == session.session_date,
                TimeSlot.start_time == session.start_time,
            )
            .first()
        )
        if existing_slot:
            slot = existing_slot
            slot.status = "Available"
            slot.is_released_slot = True
            slot.released_from_session_id = session.id
        else:
            vehicle = db.query(Vehicle).filter(Vehicle.id == session.vehicle_id).first() if session.vehicle_id else None
            slot = TimeSlot(
                slot_date=session.session_date,
                start_time=session.start_time,
                end_time=session.end_time,
                instructor_id=session.instructor_id,
                vehicle_id=session.vehicle_id,
                vehicle_category=vehicle.category if vehicle else "LMV",
                status="Available",
                is_released_slot=True,
                released_from_session_id=session.id,
            )
            db.add(slot)
            db.flush()
            session.time_slot_id = slot.id

    # Find eligible active students (exclude the student who took leave)
    eligible_students = (
        db.query(Student)
        .join(Course, Student.course_id == Course.id, isouter=True)
        .filter(
            Student.id != session.student_id,
            Student.deleted_at.is_(None),
            Student.registration_status.in_(["Approved", "Active"]),
            or_(
                Course.vehicle_category_required == slot.vehicle_category,
                Student.course_id.is_(None),
            ),
        )
        .all()
    )

    notified = notify_users(
        db,
        user_ids=[s.user_id for s in eligible_students],
        event_type="slot_available",
        title="New Training Slot Available",
        message=(
            f"A {slot.vehicle_category} slot on {slot.slot_date.isoformat()} "
            f"({slot.start_time.strftime('%H:%M')} - {slot.end_time.strftime('%H:%M')}) just opened up. "
            "Book it now before it is claimed."
        ),
        entity_type="time_slot",
        entity_id=slot.id,
    )
    log_audit(
        db,
        action="SLOT_RELEASED",
        entity_type="time_slot",
        entity_id=slot.id,
        actor=actor,
        new_value={"released_from_session": str(session.id), "notified_students": notified},
    )
    return slot, notified


def atomic_book_slot(
    db: Session,
    *,
    slot_id: uuid.UUID,
    student: Student,
    actor: Optional[User] = None,
) -> Tuple[SlotBooking, DrivingSession]:
    """
    Atomic first-successful-booking transaction preventing double booking.
    Uses SELECT ... FOR UPDATE on PostgreSQL and conditional UPDATE + UNIQUE(time_slot_id)
    constraint on all engines (including SQLite) for strict concurrency safety.
    """
    # Acquire row lock where supported (PostgreSQL)
    try:
        query = db.query(TimeSlot).filter(TimeSlot.id == slot_id)
        if not settings.is_sqlite:
            query = query.with_for_update()
        slot = query.first()

        if not slot:
            raise HTTPException(status_code=404, detail="Time slot not found")

        # Prevent same student double-booking overlapping time
        overlapping = (
            db.query(DrivingSession)
            .filter(
                DrivingSession.student_id == student.id,
                DrivingSession.session_date == slot.slot_date,
                DrivingSession.status.in_(["Scheduled", "In Progress"]),
            )
            .all()
        )
        for existing in overlapping:
            if _times_overlap(slot.start_time, slot.end_time, existing.start_time, existing.end_time):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="You already have a driving session overlapping this time slot.",
                )

        # Atomic conditional state flip: only succeeds if status is still 'Available'
        updated = (
            db.query(TimeSlot)
            .filter(TimeSlot.id == slot_id, TimeSlot.status == "Available")
            .update({TimeSlot.status: "Booked", TimeSlot.updated_at: utcnow()}, synchronize_session=False)
        )
        if updated != 1:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This slot has already been booked by another student.",
            )

        # Count lesson number
        lesson_num = (
            db.query(DrivingSession).filter(DrivingSession.student_id == student.id).count() + 1
        )
        duration_mins = (
            (slot.end_time.hour * 60 + slot.end_time.minute)
            - (slot.start_time.hour * 60 + slot.start_time.minute)
        )
        session_obj = DrivingSession(
            student_id=student.id,
            instructor_id=slot.instructor_id,
            vehicle_id=slot.vehicle_id,
            time_slot_id=slot.id,
            session_date=slot.slot_date,
            start_time=slot.start_time,
            end_time=slot.end_time,
            duration_minutes=max(duration_mins, 30),
            lesson_number=lesson_num,
            topic="Extra Practice / Released Slot Booking",
            status="Scheduled",
        )
        db.add(session_obj)
        db.flush()

        # UNIQUE(time_slot_id) provides a hard DB-level guarantee against double booking
        booking = SlotBooking(
            time_slot_id=slot.id,
            student_id=student.id,
            driving_session_id=session_obj.id,
            status="Confirmed",
            booked_at=utcnow(),
        )
        db.add(booking)
        db.flush()

        create_notification(
            db,
            user_id=student.user_id,
            event_type="slot_booked",
            title="Slot Booking Confirmed",
            message=(
                f"Your session on {slot.slot_date.isoformat()} "
                f"({slot.start_time.strftime('%H:%M')} - {slot.end_time.strftime('%H:%M')}) is confirmed."
            ),
            entity_type="slot_booking",
            entity_id=booking.id,
        )
        instructor = db.query(Instructor).filter(Instructor.id == slot.instructor_id).first()
        if instructor:
            create_notification(
                db,
                user_id=instructor.user_id,
                event_type="session_scheduled",
                title="Released Slot Claimed",
                message=(
                    f"Student {student.registration_code} booked your released slot on "
                    f"{slot.slot_date.isoformat()} at {slot.start_time.strftime('%H:%M')}."
                ),
                entity_type="driving_session",
                entity_id=session_obj.id,
            )
        log_audit(
            db,
            action="SLOT_BOOKED",
            entity_type="slot_booking",
            entity_id=booking.id,
            actor=actor,
            new_value={
                "time_slot_id": str(slot.id),
                "student_id": str(student.id),
                "session_id": str(session_obj.id),
            },
        )
        recalculate_student_progress(db, student.id)
        db.commit()
        db.refresh(booking)
        db.refresh(session_obj)
        return booking, session_obj
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This slot has already been booked by another student.",
        )
