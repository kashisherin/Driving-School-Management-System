from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.db.base import utcnow
from app.db.session import get_db
from app.models import Course, User
from app.schemas import CourseCreate, CourseUpdate
from app.services.audit_service import log_audit

router = APIRouter(prefix="/courses", tags=["Courses"])


def _serialize_course(c: Course) -> dict:
    return {
        "id": str(c.id),
        "code": c.code,
        "name": c.name,
        "licence_category": c.licence_category,
        "description": c.description,
        "duration_days": c.duration_days,
        "total_sessions": c.total_sessions,
        "session_duration_minutes": c.session_duration_minutes,
        "base_fee": float(c.base_fee),
        "additional_charges": float(c.additional_charges),
        "total_fee": float(c.base_fee) + float(c.additional_charges),
        "additional_charges_note": c.additional_charges_note,
        "eligibility_info": c.eligibility_info,
        "features": c.features,
        "available_schedules": c.available_schedules,
        "vehicle_category_required": c.vehicle_category_required,
        "is_active": c.is_active,
        "created_at": c.created_at.isoformat(),
    }


@router.get("")
def list_courses(
    category: Optional[str] = Query(default=None),
    include_inactive: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    q = db.query(Course).filter(Course.deleted_at.is_(None))
    if not include_inactive:
        q = q.filter(Course.is_active.is_(True))
    if category:
        q = q.filter(Course.licence_category.ilike(f"%{category}%"))
    items = q.order_by(Course.base_fee.asc()).all()
    return {"items": [_serialize_course(c) for c in items], "total": len(items)}


@router.get("/{course_id}")
def get_course(course_id: uuid.UUID, db: Session = Depends(get_db)):
    course = db.query(Course).filter(Course.id == course_id, Course.deleted_at.is_(None)).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return _serialize_course(course)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_course(
    payload: CourseCreate,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    if db.query(Course).filter(Course.code == payload.code.upper().strip()).first():
        raise HTTPException(status_code=409, detail="Course code already exists")
    course = Course(
        code=payload.code.upper().strip(),
        name=payload.name.strip(),
        licence_category=payload.licence_category.strip(),
        description=payload.description,
        duration_days=payload.duration_days,
        total_sessions=payload.total_sessions,
        session_duration_minutes=payload.session_duration_minutes,
        base_fee=payload.base_fee,
        additional_charges=payload.additional_charges,
        additional_charges_note=payload.additional_charges_note,
        eligibility_info=payload.eligibility_info,
        features=payload.features,
        available_schedules=payload.available_schedules,
        vehicle_category_required=payload.vehicle_category_required.strip(),
        is_active=payload.is_active,
    )
    db.add(course)
    db.flush()
    log_audit(
        db,
        action="COURSE_CREATED",
        entity_type="course",
        entity_id=course.id,
        actor=admin,
        new_value={"code": course.code, "base_fee": float(course.base_fee)},
    )
    db.commit()
    db.refresh(course)
    return _serialize_course(course)


@router.patch("/{course_id}")
def update_course(
    course_id: uuid.UUID,
    payload: CourseUpdate,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    course = db.query(Course).filter(Course.id == course_id, Course.deleted_at.is_(None)).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    prev = {"name": course.name, "base_fee": float(course.base_fee), "is_active": course.is_active}
    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(course, k, v)
    log_audit(
        db,
        action="COURSE_UPDATED",
        entity_type="course",
        entity_id=course.id,
        actor=admin,
        previous_value=prev,
        new_value=updates,
    )
    db.commit()
    db.refresh(course)
    return _serialize_course(course)


@router.delete("/{course_id}")
def delete_course(
    course_id: uuid.UUID,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    course = db.query(Course).filter(Course.id == course_id, Course.deleted_at.is_(None)).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    course.is_active = False
    course.deleted_at = utcnow()
    log_audit(
        db,
        action="COURSE_DEACTIVATED",
        entity_type="course",
        entity_id=course.id,
        actor=admin,
    )
    db.commit()
    return {"message": "Course archived"}
