from __future__ import annotations

import uuid
from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.deps import require_roles
from app.core.security import hash_password
from app.db.base import utcnow
from app.db.session import get_db
from app.models import (
    AccessibilityRequest,
    AuditLog,
    Course,
    CourseRegistration,
    DrivingSession,
    DrivingTest,
    Evaluation,
    Instructor,
    InstructorAssignment,
    InstructorLeave,
    Invoice,
    Role,
    Student,
    StudentLeave,
    StudentProgress,
    User,
    Vehicle,
)
from app.schemas import (
    AssignInstructorRequest,
    DrivingTestUpsert,
    InstructorCreateAdmin,
    InstructorUpdateAdmin,
    SessionCreate,
    StudentCreateAdmin,
    StudentUpdateAdmin,
)
from app.services.audit_service import log_audit
from app.services.notification_service import create_notification, get_notification_channels_status
from app.services.progress_service import recalculate_student_progress
from app.services.scheduling_service import (
    assign_student_to_instructor,
    detect_scheduling_conflicts,
    get_active_student_count,
    suggest_replacement_instructors,
)

router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get("/dashboard")
def get_admin_dashboard(
    _: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    today = date.today()
    total_students = db.query(Student).filter(Student.deleted_at.is_(None)).count()
    active_students = (
        db.query(Student)
        .filter(Student.deleted_at.is_(None), Student.registration_status.in_(["Approved", "Active"]))
        .count()
    )
    pending_regs = (
        db.query(CourseRegistration)
        .filter(CourseRegistration.status.in_(["Submitted", "Under Review", "Documents Required"]))
        .count()
    )
    total_instructors = db.query(Instructor).filter(Instructor.deleted_at.is_(None)).count()
    available_instructors = (
        db.query(Instructor)
        .filter(Instructor.deleted_at.is_(None), Instructor.availability_status.in_(["Available", "Active"]))
        .count()
    )
    total_vehicles = db.query(Vehicle).filter(Vehicle.deleted_at.is_(None)).count()
    available_vehicles = (
        db.query(Vehicle).filter(Vehicle.deleted_at.is_(None), Vehicle.status == "Available").count()
    )
    maint_vehicles = (
        db.query(Vehicle).filter(Vehicle.deleted_at.is_(None), Vehicle.status == "Maintenance").count()
    )
    todays_sessions = (
        db.query(DrivingSession).filter(DrivingSession.session_date == today).count()
    )
    pending_student_leaves = (
        db.query(StudentLeave).filter(StudentLeave.status == "Pending").count()
    )
    pending_instructor_leaves = (
        db.query(InstructorLeave).filter(InstructorLeave.status == "Pending").count()
    )
    upcoming_tests = (
        db.query(DrivingTest)
        .filter(DrivingTest.status == "Scheduled", DrivingTest.test_date >= today)
        .count()
    )
    pending_accessibility = (
        db.query(AccessibilityRequest)
        .filter(AccessibilityRequest.status.in_(["Submitted", "Under Review"]))
        .count()
    )

    invoices = db.query(Invoice).all()
    total_revenue = sum(float(i.paid_amount) for i in invoices)
    total_billed = sum(float(i.total_amount) for i in invoices)
    outstanding_fees = max(0.0, total_billed - total_revenue)

    # Course distribution chart
    course_dist_rows = (
        db.query(Course.licence_category, func.count(Student.id))
        .join(Student, Student.course_id == Course.id, isouter=True)
        .filter(Course.deleted_at.is_(None))
        .group_by(Course.licence_category)
        .all()
    )
    course_distribution = [
        {"category": cat, "students": int(cnt)} for cat, cnt in course_dist_rows
    ]

    # Instructor workload chart
    instructors = (
        db.query(Instructor)
        .options(joinedload(Instructor.user))
        .filter(Instructor.deleted_at.is_(None))
        .all()
    )
    instructor_workload = [
        {
            "name": i.user.full_name.split()[0] if i.user else i.instructor_code,
            "full_name": i.user.full_name if i.user else i.instructor_code,
            "assigned": get_active_student_count(db, i.id),
            "capacity": i.max_students,
        }
        for i in instructors
    ]

    # Vehicle status distribution
    vehicle_status_rows = (
        db.query(Vehicle.status, func.count(Vehicle.id))
        .filter(Vehicle.deleted_at.is_(None))
        .group_by(Vehicle.status)
        .all()
    )
    vehicle_utilisation = [{"status": s, "count": int(c)} for s, c in vehicle_status_rows]

    # Monthly registrations & revenue (last 6 months aggregated from DB)
    regs = db.query(CourseRegistration).all()
    month_buckets: dict[str, dict] = {}
    for offset in range(5, -1, -1):
        d = (today.replace(day=1) - timedelta(days=offset * 28)).replace(day=1)
        key = d.strftime("%Y-%m")
        month_buckets[key] = {"month": d.strftime("%b"), "registrations": 0, "revenue": 0.0}
    for r in regs:
        k = (r.submitted_at or r.created_at).strftime("%Y-%m")
        if k in month_buckets:
            month_buckets[k]["registrations"] += 1
    for inv in invoices:
        k = inv.created_at.strftime("%Y-%m")
        if k in month_buckets:
            month_buckets[k]["revenue"] = round(month_buckets[k]["revenue"] + float(inv.paid_amount), 2)
    monthly_series = list(month_buckets.values())

    # Completed vs pending courses
    completed_courses = (
        db.query(StudentProgress).filter(StudentProgress.completion_percentage >= 100.0).count()
    )
    in_progress_courses = max(0, total_students - completed_courses)

    # Recent audit entries
    recent_audit = (
        db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(6).all()
    )

    return {
        "kpis": {
            "total_students": total_students,
            "active_students": active_students,
            "pending_registrations": pending_regs,
            "total_instructors": total_instructors,
            "available_instructors": available_instructors,
            "total_vehicles": total_vehicles,
            "available_vehicles": available_vehicles,
            "vehicles_under_maintenance": maint_vehicles,
            "todays_sessions": todays_sessions,
            "pending_leave_requests": pending_student_leaves + pending_instructor_leaves,
            "upcoming_driving_tests": upcoming_tests,
            "pending_accessibility": pending_accessibility,
            "total_revenue": round(total_revenue, 2),
            "outstanding_fees": round(outstanding_fees, 2),
            "currency": settings.DEFAULT_CURRENCY,
        },
        "charts": {
            "monthly_trends": monthly_series,
            "course_distribution": course_distribution,
            "instructor_workload": instructor_workload,
            "vehicle_utilisation": vehicle_utilisation,
            "course_completion": [
                {"name": "Completed", "value": completed_courses},
                {"name": "In Progress / Pending", "value": in_progress_courses},
            ],
        },
        "recent_activity": [
            {
                "id": str(a.id),
                "actor": a.actor_name,
                "action": a.action,
                "entity_type": a.entity_type,
                "created_at": a.created_at.isoformat(),
            }
            for a in recent_audit
        ],
    }


@router.get("/students")
def list_students_admin(
    search: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None),
    course_id: Optional[uuid.UUID] = Query(default=None),
    _: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    q = (
        db.query(Student)
        .options(
            joinedload(Student.user),
            joinedload(Student.course),
            joinedload(Student.assigned_vehicle),
            joinedload(Student.progress),
        )
        .filter(Student.deleted_at.is_(None))
    )
    if status_filter:
        q = q.filter(Student.registration_status == status_filter)
    if course_id:
        q = q.filter(Student.course_id == course_id)
    students = q.order_by(Student.created_at.desc()).all()

    active_assignments = (
        db.query(InstructorAssignment)
        .options(joinedload(InstructorAssignment.instructor).joinedload(Instructor.user))
        .filter(InstructorAssignment.is_active.is_(True))
        .all()
    )
    assignment_map = {str(a.student_id): a.instructor for a in active_assignments}

    items = []
    for st in students:
        if search:
            term = search.lower()
            haystack = " ".join(
                [
                    st.registration_code or "",
                    st.user.full_name if st.user else "",
                    st.user.email if st.user else "",
                    st.user.phone if st.user else "",
                ]
            ).lower()
            if term not in haystack:
                continue
        inst = assignment_map.get(str(st.id))
        prog = st.progress
        items.append(
            {
                "id": str(st.id),
                "name": st.user.full_name if st.user else "",
                "email": st.user.email if st.user else "",
                "phone": st.user.phone if st.user else None,
                "is_active": st.user.is_active if st.user else False,
                "registration_code": st.registration_code,
                "registration_status": st.registration_status,
                "course_id": str(st.course_id) if st.course_id else None,
                "course_name": st.course.name if st.course else None,
                "course_category": st.course.licence_category if st.course else None,
                "instructor_id": str(inst.id) if inst else None,
                "instructor_name": inst.user.full_name if inst and inst.user else None,
                "vehicle_id": str(st.assigned_vehicle_id) if st.assigned_vehicle_id else None,
                "vehicle_name": st.assigned_vehicle.name if st.assigned_vehicle else None,
                "preferred_time_label": st.preferred_time_label,
                "completion_percentage": prog.completion_percentage if prog else 0,
                "classes_completed": prog.classes_completed if prog else 0,
                "total_classes": prog.total_classes if prog else 0,
                "overall_average": prog.overall_average if prog else None,
                "test_readiness": prog.test_readiness if prog else "Needs More Practice",
            }
        )
    return {"items": items, "total": len(items)}


@router.post("/students", status_code=status.HTTP_201_CREATED)
def create_student_admin(
    payload: StudentCreateAdmin,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    role = db.query(Role).filter(Role.name == "STUDENT").first()
    user = User(
        email=email,
        phone=payload.phone.strip(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role_id=role.id,
        is_active=True,
    )
    db.add(user)
    db.flush()
    seq = db.query(Student).count() + 1
    st = Student(
        user_id=user.id,
        registration_code=f"FG-{utcnow().strftime('%Y%m')}-{seq:04d}",
        course_id=payload.course_id,
        address=payload.address,
        date_of_birth=payload.date_of_birth,
        registration_status=payload.registration_status,
        preferred_time_label=payload.preferred_time_label,
    )
    db.add(st)
    db.flush()
    if payload.course_id:
        course = db.query(Course).filter(Course.id == payload.course_id).first()
        if course:
            db.add(
                Invoice(
                    invoice_number=f"INV-{utcnow().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}",
                    student_id=st.id,
                    course_id=course.id,
                    description=f"Course Fee: {course.name}",
                    total_amount=float(course.base_fee) + float(course.additional_charges),
                    paid_amount=0,
                    status="Unpaid",
                )
            )
    recalculate_student_progress(db, st.id)
    log_audit(db, action="STUDENT_CREATED", entity_type="student", entity_id=st.id, actor=admin, new_value={"email": email})
    db.commit()
    return {"id": str(st.id), "registration_code": st.registration_code}


@router.patch("/students/{student_id}")
def update_student_admin(
    student_id: uuid.UUID,
    payload: StudentUpdateAdmin,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    st = db.query(Student).options(joinedload(Student.user)).filter(Student.id == student_id).first()
    if not st:
        raise HTTPException(status_code=404, detail="Student not found")
    updates = payload.model_dump(exclude_unset=True)
    if "full_name" in updates and st.user:
        st.user.full_name = updates.pop("full_name")
    if "phone" in updates and st.user:
        st.user.phone = updates.pop("phone")
    if "is_active" in updates and st.user:
        st.user.is_active = updates.pop("is_active")
    for k, v in updates.items():
        setattr(st, k, v)
    recalculate_student_progress(db, st.id)
    log_audit(db, action="STUDENT_UPDATED", entity_type="student", entity_id=st.id, actor=admin, new_value=payload.model_dump(exclude_unset=True))
    db.commit()
    return {"id": str(st.id), "status": "updated"}


@router.get("/instructors")
def list_instructors_admin(
    _: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    instructors = (
        db.query(Instructor)
        .options(joinedload(Instructor.user), joinedload(Instructor.assigned_vehicle))
        .filter(Instructor.deleted_at.is_(None))
        .order_by(Instructor.instructor_code.asc())
        .all()
    )
    items = []
    for inst in instructors:
        count = get_active_student_count(db, inst.id)
        evals = db.query(Evaluation).filter(Evaluation.instructor_id == inst.id).all()
        avg_given = round(sum(e.overall_score for e in evals) / len(evals), 1) if evals else None
        items.append(
            {
                "id": str(inst.id),
                "instructor_code": inst.instructor_code,
                "name": inst.user.full_name if inst.user else "",
                "email": inst.user.email if inst.user else "",
                "phone": inst.user.phone if inst.user else None,
                "is_active": inst.user.is_active if inst.user else False,
                "licence_number": inst.licence_number,
                "qualifications": inst.qualifications,
                "experience_years": inst.experience_years,
                "specializations": inst.specializations,
                "max_students": inst.max_students,
                "active_students": count,
                "capacity_label": f"{count}/{inst.max_students}",
                "availability_status": inst.availability_status,
                "is_accessibility_certified": inst.is_accessibility_certified,
                "assigned_vehicle_id": str(inst.assigned_vehicle_id) if inst.assigned_vehicle_id else None,
                "assigned_vehicle_name": inst.assigned_vehicle.name if inst.assigned_vehicle else None,
                "evaluations_given": len(evals),
                "avg_score_given": avg_given,
            }
        )
    return {"items": items, "total": len(items)}


@router.post("/instructors", status_code=status.HTTP_201_CREATED)
def create_instructor_admin(
    payload: InstructorCreateAdmin,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    if db.query(Instructor).filter(Instructor.licence_number == payload.licence_number).first():
        raise HTTPException(status_code=409, detail="Licence number already registered")
    role = db.query(Role).filter(Role.name == "INSTRUCTOR").first()
    user = User(
        email=email,
        phone=payload.phone.strip(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role_id=role.id,
        is_active=True,
    )
    db.add(user)
    db.flush()
    seq = db.query(Instructor).count() + 1
    inst = Instructor(
        user_id=user.id,
        instructor_code=f"INS-{seq:03d}",
        licence_number=payload.licence_number.strip(),
        qualifications=payload.qualifications,
        experience_years=payload.experience_years,
        specializations=payload.specializations,
        max_students=min(payload.max_students, settings.MAX_STUDENTS_PER_INSTRUCTOR),
        assigned_vehicle_id=payload.assigned_vehicle_id,
        is_accessibility_certified=payload.is_accessibility_certified,
    )
    db.add(inst)
    db.flush()
    log_audit(db, action="INSTRUCTOR_CREATED", entity_type="instructor", entity_id=inst.id, actor=admin, new_value={"code": inst.instructor_code})
    db.commit()
    return {"id": str(inst.id), "instructor_code": inst.instructor_code}


@router.patch("/instructors/{instructor_id}")
def update_instructor_admin(
    instructor_id: uuid.UUID,
    payload: InstructorUpdateAdmin,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    inst = db.query(Instructor).options(joinedload(Instructor.user)).filter(Instructor.id == instructor_id).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Instructor not found")
    updates = payload.model_dump(exclude_unset=True)
    if "full_name" in updates and inst.user:
        inst.user.full_name = updates.pop("full_name")
    if "phone" in updates and inst.user:
        inst.user.phone = updates.pop("phone")
    if "is_active" in updates and inst.user:
        inst.user.is_active = updates.pop("is_active")
    for k, v in updates.items():
        setattr(inst, k, v)
    log_audit(db, action="INSTRUCTOR_UPDATED", entity_type="instructor", entity_id=inst.id, actor=admin, new_value=payload.model_dump(exclude_unset=True))
    db.commit()
    return {"id": str(inst.id), "status": "updated"}


@router.post("/assign-instructor")
def assign_instructor(
    payload: AssignInstructorRequest,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    assignment = assign_student_to_instructor(
        db,
        student_id=payload.student_id,
        instructor_id=payload.instructor_id,
        actor=admin,
        reason=payload.reason or "Admin allocation",
    )
    db.commit()
    return {"id": str(assignment.id), "student_id": str(assignment.student_id), "instructor_id": str(assignment.instructor_id)}


@router.get("/registrations")
def list_registrations_admin(
    status_filter: Optional[str] = Query(default=None),
    _: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    from app.api.v1.registrations import _serialize_reg
    q = (
        db.query(CourseRegistration)
        .options(joinedload(CourseRegistration.course), joinedload(CourseRegistration.documents))
        .order_by(CourseRegistration.created_at.desc())
    )
    if status_filter:
        q = q.filter(CourseRegistration.status == status_filter)
    regs = q.all()
    return {"items": [_serialize_reg(r) for r in regs], "total": len(regs)}


@router.get("/sessions")
def list_sessions_admin(
    _: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    sessions = (
        db.query(DrivingSession)
        .options(
            joinedload(DrivingSession.student).joinedload(Student.user),
            joinedload(DrivingSession.instructor).joinedload(Instructor.user),
            joinedload(DrivingSession.vehicle),
        )
        .order_by(DrivingSession.session_date.desc(), DrivingSession.start_time.asc())
        .limit(100)
        .all()
    )
    return {
        "items": [
            {
                "id": str(s.id),
                "session_date": s.session_date.isoformat(),
                "start_time": s.start_time.strftime("%H:%M"),
                "end_time": s.end_time.strftime("%H:%M"),
                "student_name": s.student.user.full_name if s.student and s.student.user else None,
                "instructor_name": s.instructor.user.full_name if s.instructor and s.instructor.user else None,
                "vehicle_name": s.vehicle.name if s.vehicle else None,
                "topic": s.topic,
                "status": s.status,
            }
            for s in sessions
        ],
        "total": len(sessions),
    }


@router.post("/sessions", status_code=status.HTTP_201_CREATED)
def schedule_session_admin(
    payload: SessionCreate,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    conflicts = detect_scheduling_conflicts(
        db,
        student_id=payload.student_id,
        instructor_id=payload.instructor_id,
        vehicle_id=payload.vehicle_id,
        session_date=payload.session_date,
        start_time=payload.start_time,
        end_time=payload.end_time,
    )
    if conflicts:
        suggestions = suggest_replacement_instructors(
            db,
            leaving_instructor_id=payload.instructor_id,
            start_date=payload.session_date,
            end_date=payload.session_date,
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"message": "Scheduling conflict detected", "conflicts": conflicts, "suggestions": suggestions[:3]},
        )

    lesson_num = db.query(DrivingSession).filter(DrivingSession.student_id == payload.student_id).count() + 1
    duration_mins = (
        (payload.end_time.hour * 60 + payload.end_time.minute)
        - (payload.start_time.hour * 60 + payload.start_time.minute)
    )
    sess = DrivingSession(
        student_id=payload.student_id,
        instructor_id=payload.instructor_id,
        vehicle_id=payload.vehicle_id,
        session_date=payload.session_date,
        start_time=payload.start_time,
        end_time=payload.end_time,
        duration_minutes=max(duration_mins, 30),
        lesson_number=lesson_num,
        topic=payload.topic,
        notes=payload.notes,
        status="Scheduled",
    )
    db.add(sess)
    db.flush()

    student = db.query(Student).filter(Student.id == payload.student_id).first()
    if student:
        create_notification(
            db,
            user_id=student.user_id,
            event_type="session_scheduled",
            title="New Driving Session Scheduled",
            message=f"Lesson #{lesson_num} scheduled on {payload.session_date.isoformat()} at {payload.start_time.strftime('%H:%M')}.",
            entity_type="driving_session",
            entity_id=sess.id,
        )
        recalculate_student_progress(db, student.id)
    log_audit(db, action="SESSION_SCHEDULED", entity_type="driving_session", entity_id=sess.id, actor=admin, new_value={"date": payload.session_date.isoformat()})
    db.commit()
    return {"id": str(sess.id), "lesson_number": lesson_num, "status": sess.status}


@router.get("/leaves")
def list_all_leaves_admin(
    _: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    from app.api.v1.leaves_and_slots import _serialize_student_leave
    s_leaves = (
        db.query(StudentLeave)
        .options(joinedload(StudentLeave.student).joinedload(Student.user), joinedload(StudentLeave.session))
        .order_by(StudentLeave.created_at.desc())
        .all()
    )
    i_leaves = (
        db.query(InstructorLeave)
        .options(
            joinedload(InstructorLeave.instructor).joinedload(Instructor.user),
            joinedload(InstructorLeave.suggested_replacement).joinedload(Instructor.user),
        )
        .order_by(InstructorLeave.created_at.desc())
        .all()
    )
    return {
        "student_leaves": [_serialize_student_leave(lv) for lv in s_leaves],
        "instructor_leaves": [
            {
                "id": str(lv.id),
                "instructor_id": str(lv.instructor_id),
                "instructor_name": lv.instructor.user.full_name if lv.instructor and lv.instructor.user else None,
                "start_date": lv.start_date.isoformat(),
                "end_date": lv.end_date.isoformat(),
                "reason": lv.reason,
                "status": lv.status,
                "affected_student_count": lv.affected_student_count,
                "suggested_replacement_id": str(lv.suggested_replacement_id) if lv.suggested_replacement_id else None,
                "suggested_replacement_name": (
                    lv.suggested_replacement.user.full_name
                    if lv.suggested_replacement and lv.suggested_replacement.user
                    else None
                ),
                "conflict_note": lv.conflict_note,
                "suggestions": suggest_replacement_instructors(
                    db,
                    leaving_instructor_id=lv.instructor_id,
                    start_date=lv.start_date,
                    end_date=lv.end_date,
                )
                if lv.status == "Pending"
                else [],
                "created_at": lv.created_at.isoformat(),
            }
            for lv in i_leaves
        ],
    }


@router.get("/tests")
def list_driving_tests(
    _: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    tests = (
        db.query(DrivingTest)
        .options(
            joinedload(DrivingTest.student).joinedload(Student.user),
            joinedload(DrivingTest.instructor).joinedload(Instructor.user),
            joinedload(DrivingTest.vehicle),
        )
        .order_by(DrivingTest.test_date.asc().nulls_last())
        .all()
    )
    today = date.today()
    return {
        "items": [
            {
                "id": str(t.id),
                "student_id": str(t.student_id),
                "student_name": t.student.user.full_name if t.student and t.student.user else None,
                "registration_code": t.student.registration_code if t.student else None,
                "instructor_name": t.instructor.user.full_name if t.instructor and t.instructor.user else None,
                "vehicle_name": t.vehicle.name if t.vehicle else None,
                "test_date": t.test_date.isoformat() if t.test_date else None,
                "days_remaining": (t.test_date - today).days if t.test_date else None,
                "test_centre": t.test_centre,
                "test_category": t.test_category,
                "status": t.status,
                "result": t.result,
                "remarks": t.remarks,
            }
            for t in tests
        ],
        "total": len(tests),
    }


@router.post("/tests", status_code=201)
def upsert_driving_test(
    payload: DrivingTestUpsert,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    student = db.query(Student).filter(Student.id == payload.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    test = db.query(DrivingTest).filter(DrivingTest.student_id == payload.student_id).first()
    if not test:
        test = DrivingTest(student_id=payload.student_id, test_category=payload.test_category)
        db.add(test)
    test.instructor_id = payload.instructor_id
    test.vehicle_id = payload.vehicle_id
    test.test_date = payload.test_date
    test.test_centre = payload.test_centre
    test.test_category = payload.test_category
    test.status = payload.status
    test.result = payload.result
    test.remarks = payload.remarks
    db.flush()

    create_notification(
        db,
        user_id=student.user_id,
        event_type="driving_test_updated",
        title="Driving Test Update",
        message=(
            f"Your driving test status is '{test.status}'"
            + (f" on {test.test_date.isoformat()} at {test.test_centre or 'assigned RTO'}." if test.test_date else ".")
        ),
        entity_type="driving_test",
        entity_id=test.id,
    )
    log_audit(
        db,
        action="DRIVING_TEST_ALLOCATED",
        entity_type="driving_test",
        entity_id=test.id,
        actor=admin,
        new_value={"student_id": str(student.id), "date": str(test.test_date), "status": test.status},
    )
    db.commit()
    return {"id": str(test.id), "status": test.status}


@router.get("/audit-logs")
def list_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    _: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return {
        "items": [
            {
                "id": str(a.id),
                "actor_name": a.actor_name,
                "actor_role": a.actor_role,
                "action": a.action,
                "entity_type": a.entity_type,
                "entity_id": a.entity_id,
                "previous_value": a.previous_value,
                "new_value": a.new_value,
                "ip_address": a.ip_address,
                "created_at": a.created_at.isoformat(),
            }
            for a in logs
        ],
        "total": len(logs),
    }


@router.get("/settings")
def get_system_settings(_: User = Depends(require_roles("ADMIN"))):
    return {
        "app_name": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "max_students_per_instructor": settings.MAX_STUDENTS_PER_INSTRUCTOR,
        "default_currency": settings.DEFAULT_CURRENCY,
        "payment_provider": settings.PAYMENT_PROVIDER,
        "ollama_base_url": settings.OLLAMA_BASE_URL,
        "ollama_model": settings.OLLAMA_MODEL,
        "database_engine": "SQLite (Local Dev)" if settings.is_sqlite else "PostgreSQL",
        "notification_channels": get_notification_channels_status(),
    }
