from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_current_student, get_current_user, require_roles
from app.db.base import utcnow
from app.db.session import get_db
from app.models import (
    Course,
    CourseRegistration,
    Invoice,
    RegistrationDocument,
    Student,
    User,
    Vehicle,
)
from app.schemas import RegistrationActionRequest, RegistrationCreate
from app.services.audit_service import log_audit
from app.services.file_service import resolve_upload_path, save_secure_upload
from app.services.notification_service import create_notification, notify_admins
from app.services.progress_service import recalculate_student_progress
from app.services.scheduling_service import assign_student_to_instructor

router = APIRouter(prefix="/registrations", tags=["Registrations"])


def _serialize_reg(r: CourseRegistration) -> dict:
    return {
        "id": str(r.id),
        "registration_number": r.registration_number,
        "student_id": str(r.student_id),
        "student_name": r.applicant_full_name,
        "phone": r.applicant_phone,
        "dob": r.applicant_dob,
        "address": r.applicant_address,
        "preferred_language": r.preferred_language,
        "preferred_schedule": r.preferred_schedule,
        "course_id": str(r.course_id),
        "course_name": r.course.name if r.course else None,
        "course_code": r.course.code if r.course else None,
        "licence_category": r.course.licence_category if r.course else None,
        "total_fee": float(r.total_fee),
        "payment_status": r.payment_status,
        "status": r.status,
        "rejection_reason": r.rejection_reason,
        "admin_notes": r.admin_notes,
        "submitted_at": r.submitted_at.isoformat() if r.submitted_at else None,
        "reviewed_at": r.reviewed_at.isoformat() if r.reviewed_at else None,
        "documents": [
            {
                "id": str(d.id),
                "document_type": d.document_type,
                "original_filename": d.original_filename,
                "content_type": d.content_type,
                "file_size_bytes": d.file_size_bytes,
                "verification_status": d.verification_status,
                "uploaded_at": d.created_at.isoformat(),
            }
            for d in (r.documents or [])
        ],
        "created_at": r.created_at.isoformat(),
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_registration(
    payload: RegistrationCreate,
    student: Student = Depends(get_current_student),
    current_user: User = Depends(require_roles("STUDENT")),
    db: Session = Depends(get_db),
):
    course = db.query(Course).filter(Course.id == payload.course_id, Course.is_active.is_(True)).first()
    if not course:
        raise HTTPException(status_code=404, detail="Selected course is not available")

    total_fee = float(course.base_fee) + float(course.additional_charges)
    seq = db.query(CourseRegistration).count() + 1
    reg_number = f"FG-{utcnow().strftime('%Y%m')}-{seq:04d}-{uuid.uuid4().hex[:3].upper()}"
    reg_status = "Submitted" if payload.confirm else "Draft"

    reg = CourseRegistration(
        registration_number=reg_number,
        student_id=student.id,
        course_id=course.id,
        status=reg_status,
        applicant_full_name=payload.applicant_full_name.strip(),
        applicant_phone=payload.applicant_phone.strip(),
        applicant_dob=payload.applicant_dob,
        applicant_address=payload.applicant_address,
        preferred_language=payload.preferred_language,
        preferred_schedule=payload.preferred_schedule,
        total_fee=total_fee,
        payment_status="Pending",
        submitted_at=utcnow() if payload.confirm else None,
    )
    db.add(reg)
    student.course_id = course.id
    student.registration_status = reg_status
    student.registration_code = reg_number
    if payload.applicant_address:
        student.address = payload.applicant_address
    if payload.preferred_schedule:
        student.preferred_time_label = payload.preferred_schedule

    if payload.confirm:
        db.add(
            Invoice(
                invoice_number=f"INV-{utcnow().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}",
                student_id=student.id,
                course_id=course.id,
                description=f"Course Fee: {course.name} ({course.code})",
                total_amount=total_fee,
                paid_amount=0,
                currency="INR",
                status="Unpaid",
            )
        )
        notify_admins(
            db,
            event_type="registration_submitted",
            title="New Course Registration",
            message=f"{reg.applicant_full_name} submitted {reg_number} for {course.name}.",
            entity_type="course_registration",
            entity_id=reg.id,
        )
        create_notification(
            db,
            user_id=current_user.id,
            event_type="registration_submitted",
            title="Registration Submitted",
            message=f"Registration {reg_number} is now pending administrator verification.",
            entity_type="course_registration",
            entity_id=reg.id,
        )
    db.flush()
    recalculate_student_progress(db, student.id)
    log_audit(
        db,
        action="REGISTRATION_CREATED",
        entity_type="course_registration",
        entity_id=reg.id,
        actor=current_user,
        new_value={"registration_number": reg_number, "status": reg_status},
    )
    db.commit()
    reg = (
        db.query(CourseRegistration)
        .options(joinedload(CourseRegistration.course), joinedload(CourseRegistration.documents))
        .filter(CourseRegistration.id == reg.id)
        .first()
    )
    return _serialize_reg(reg)


@router.get("/me")
def list_my_registrations(
    student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    regs = (
        db.query(CourseRegistration)
        .options(joinedload(CourseRegistration.course), joinedload(CourseRegistration.documents))
        .filter(CourseRegistration.student_id == student.id)
        .order_by(CourseRegistration.created_at.desc())
        .all()
    )
    return {"items": [_serialize_reg(r) for r in regs], "total": len(regs)}


@router.post("/{registration_id}/documents", status_code=status.HTTP_201_CREATED)
async def upload_registration_document(
    registration_id: uuid.UUID,
    document_type: str = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    reg = db.query(CourseRegistration).filter(CourseRegistration.id == registration_id).first()
    if not reg:
        raise HTTPException(status_code=404, detail="Registration not found")

    role_name = current_user.role.name if current_user.role else ""
    if role_name == "STUDENT":
        student = db.query(Student).filter(Student.user_id == current_user.id).first()
        if not student or reg.student_id != student.id:
            raise HTTPException(status_code=403, detail="Access denied")
    elif role_name != "ADMIN":
        raise HTTPException(status_code=403, detail="Access denied")

    orig_name, stored_name, size = await save_secure_upload(file, subdir="registration_docs")
    doc = RegistrationDocument(
        registration_id=reg.id,
        document_type=document_type.strip()[:64],
        original_filename=orig_name,
        stored_filename=stored_name,
        content_type=file.content_type or "application/octet-stream",
        file_size_bytes=size,
        verification_status="Pending",
    )
    db.add(doc)
    log_audit(
        db,
        action="DOCUMENT_UPLOADED",
        entity_type="registration_document",
        entity_id=doc.id,
        actor=current_user,
        new_value={"registration_id": str(reg.id), "type": document_type},
    )
    db.commit()
    db.refresh(doc)
    return {
        "id": str(doc.id),
        "document_type": doc.document_type,
        "original_filename": doc.original_filename,
        "file_size_bytes": doc.file_size_bytes,
        "verification_status": doc.verification_status,
    }


@router.get("/documents/{document_id}/download")
def download_registration_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = (
        db.query(RegistrationDocument)
        .options(joinedload(RegistrationDocument.registration))
        .filter(RegistrationDocument.id == document_id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    role_name = current_user.role.name if current_user.role else ""
    if role_name == "STUDENT":
        student = db.query(Student).filter(Student.user_id == current_user.id).first()
        if not student or doc.registration.student_id != student.id:
            raise HTTPException(status_code=403, detail="Access denied")
    elif role_name != "ADMIN":
        raise HTTPException(status_code=403, detail="Access denied")

    path = resolve_upload_path(doc.stored_filename, subdir="registration_docs")
    return FileResponse(path, media_type=doc.content_type, filename=doc.original_filename)


@router.patch("/{registration_id}/review")
def review_registration(
    registration_id: uuid.UUID,
    payload: RegistrationActionRequest,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    reg = (
        db.query(CourseRegistration)
        .options(joinedload(CourseRegistration.student), joinedload(CourseRegistration.course))
        .filter(CourseRegistration.id == registration_id)
        .first()
    )
    if not reg:
        raise HTTPException(status_code=404, detail="Registration not found")

    prev_status = reg.status
    action_to_status = {
        "Approve": "Approved",
        "Reject": "Rejected",
        "Request Documents": "Documents Required",
        "Under Review": "Under Review",
        "Cancel": "Cancelled",
    }
    new_status = action_to_status[payload.action]
    reg.status = new_status
    reg.reviewed_by_id = admin.id
    reg.reviewed_at = utcnow()
    if payload.admin_notes is not None:
        reg.admin_notes = payload.admin_notes
    if payload.payment_status:
        reg.payment_status = payload.payment_status
    if new_status == "Rejected":
        reg.rejection_reason = payload.rejection_reason or "Did not meet verification criteria"

    student = reg.student
    student.registration_status = new_status

    if new_status == "Approved":
        if payload.vehicle_id:
            vehicle = db.query(Vehicle).filter(Vehicle.id == payload.vehicle_id).first()
            if not vehicle:
                raise HTTPException(status_code=404, detail="Vehicle not found")
            student.assigned_vehicle_id = vehicle.id
            create_notification(
                db,
                user_id=student.user_id,
                event_type="vehicle_assigned",
                title="Vehicle Assigned",
                message=f"Vehicle {vehicle.name} ({vehicle.registration_number}) has been assigned for your training.",
                entity_type="vehicle",
                entity_id=vehicle.id,
            )
        if payload.instructor_id:
            assign_student_to_instructor(
                db,
                student_id=student.id,
                instructor_id=payload.instructor_id,
                actor=admin,
                reason=f"Approved registration {reg.registration_number}",
            )

    create_notification(
        db,
        user_id=student.user_id,
        event_type=f"registration_{new_status.lower().replace(' ', '_')}",
        title=f"Registration {new_status}",
        message=(
            f"Your registration {reg.registration_number} status is now '{new_status}'."
            + (f" Reason: {reg.rejection_reason}" if new_status == "Rejected" and reg.rejection_reason else "")
        ),
        entity_type="course_registration",
        entity_id=reg.id,
    )
    log_audit(
        db,
        action="REGISTRATION_REVIEWED",
        entity_type="course_registration",
        entity_id=reg.id,
        actor=admin,
        previous_value={"status": prev_status},
        new_value={"status": new_status, "notes": payload.admin_notes},
    )
    db.commit()
    reg = (
        db.query(CourseRegistration)
        .options(joinedload(CourseRegistration.course), joinedload(CourseRegistration.documents))
        .filter(CourseRegistration.id == reg.id)
        .first()
    )
    return _serialize_reg(reg)
