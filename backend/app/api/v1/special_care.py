from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_current_student, require_roles
from app.db.base import utcnow
from app.db.session import get_db
from app.models import AccessibilityEquipment, AccessibilityRequest, Invoice, Student, User
from app.schemas import AccessibilityRequestCreate, AccessibilityReviewRequest
from app.services.audit_service import log_audit
from app.services.file_service import save_secure_upload
from app.services.notification_service import create_notification, notify_admins

router = APIRouter(prefix="/special-care", tags=["Special Care & Accessibility"])


def _serialize_request(r: AccessibilityRequest) -> dict:
    return {
        "id": str(r.id),
        "student_id": str(r.student_id),
        "student_name": r.student.user.full_name if r.student and r.student.user else None,
        "registration_code": r.student.registration_code if r.student else None,
        "request_category": r.request_category,
        "description": r.description,
        "required_equipment": r.required_equipment or (r.equipment.name if r.equipment else None),
        "equipment_id": str(r.equipment_id) if r.equipment_id else None,
        "preferred_schedule": r.preferred_schedule,
        "supporting_doc_name": r.supporting_doc_name,
        "additional_cost": float(r.additional_cost),
        "status": r.status,
        "assigned_vehicle_id": str(r.assigned_vehicle_id) if r.assigned_vehicle_id else None,
        "assigned_vehicle_name": r.assigned_vehicle.name if r.assigned_vehicle else None,
        "assigned_instructor_id": str(r.assigned_instructor_id) if r.assigned_instructor_id else None,
        "assigned_instructor_name": (
            r.assigned_instructor.user.full_name
            if r.assigned_instructor and r.assigned_instructor.user
            else None
        ),
        "admin_remarks": r.admin_remarks,
        "created_at": r.created_at.isoformat(),
        "reviewed_at": r.reviewed_at.isoformat() if r.reviewed_at else None,
    }


@router.get("/equipment")
def list_equipment(db: Session = Depends(get_db)):
    items = db.query(AccessibilityEquipment).filter(AccessibilityEquipment.is_active.is_(True)).all()
    return {
        "items": [
            {
                "id": str(e.id),
                "code": e.code,
                "name": e.name,
                "category": e.category,
                "description": e.description,
                "quantity_total": e.quantity_total,
                "quantity_available": e.quantity_available,
                "additional_fee": float(e.additional_fee),
                "compatible_vehicle_categories": e.compatible_vehicle_categories,
            }
            for e in items
        ],
        "total": len(items),
    }


@router.get("/me")
def list_my_requests(
    student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(AccessibilityRequest)
        .options(
            joinedload(AccessibilityRequest.student).joinedload(Student.user),
            joinedload(AccessibilityRequest.equipment),
            joinedload(AccessibilityRequest.assigned_vehicle),
        )
        .filter(AccessibilityRequest.student_id == student.id)
        .order_by(AccessibilityRequest.created_at.desc())
        .all()
    )
    return {"items": [_serialize_request(r) for r in rows], "total": len(rows)}


@router.post("", status_code=status.HTTP_201_CREATED)
def submit_accessibility_request(
    payload: AccessibilityRequestCreate,
    student: Student = Depends(get_current_student),
    current_user: User = Depends(require_roles("STUDENT")),
    db: Session = Depends(get_db),
):
    est_cost = 0.0
    if payload.equipment_id:
        eq = db.query(AccessibilityEquipment).filter(AccessibilityEquipment.id == payload.equipment_id).first()
        if eq:
            est_cost = float(eq.additional_fee)

    req = AccessibilityRequest(
        student_id=student.id,
        request_category=payload.request_category.strip(),
        description=payload.description.strip(),
        required_equipment=payload.required_equipment,
        equipment_id=payload.equipment_id,
        preferred_schedule=payload.preferred_schedule,
        additional_cost=est_cost,
        status="Submitted",
    )
    db.add(req)
    db.flush()
    notify_admins(
        db,
        event_type="accessibility_request_submitted",
        title="New Special Care Request",
        message=f"{current_user.full_name} requested accessibility support: {payload.request_category}.",
        entity_type="accessibility_request",
        entity_id=req.id,
    )
    log_audit(
        db,
        action="ACCESSIBILITY_REQUEST_SUBMITTED",
        entity_type="accessibility_request",
        entity_id=req.id,
        actor=current_user,
        new_value={"category": payload.request_category},
    )
    db.commit()
    req = (
        db.query(AccessibilityRequest)
        .options(joinedload(AccessibilityRequest.student).joinedload(Student.user), joinedload(AccessibilityRequest.equipment))
        .filter(AccessibilityRequest.id == req.id)
        .first()
    )
    return _serialize_request(req)


@router.post("/{request_id}/document")
async def upload_supporting_doc(
    request_id: uuid.UUID,
    file: UploadFile = File(...),
    student: Student = Depends(get_current_student),
    db: Session = Depends(get_db),
):
    req = (
        db.query(AccessibilityRequest)
        .filter(AccessibilityRequest.id == request_id, AccessibilityRequest.student_id == student.id)
        .first()
    )
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    orig_name, stored_name, _ = await save_secure_upload(file, subdir="accessibility_docs")
    req.supporting_doc_name = orig_name
    req.supporting_doc_stored = stored_name
    db.commit()
    return {"id": str(req.id), "supporting_doc_name": orig_name}


@router.get("/admin/all")
def list_all_requests(
    _: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(AccessibilityRequest)
        .options(
            joinedload(AccessibilityRequest.student).joinedload(Student.user),
            joinedload(AccessibilityRequest.equipment),
            joinedload(AccessibilityRequest.assigned_vehicle),
            joinedload(AccessibilityRequest.assigned_instructor),
        )
        .order_by(AccessibilityRequest.created_at.desc())
        .all()
    )
    return {"items": [_serialize_request(r) for r in rows], "total": len(rows)}


@router.patch("/{request_id}/review")
def review_request(
    request_id: uuid.UUID,
    payload: AccessibilityReviewRequest,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    req = (
        db.query(AccessibilityRequest)
        .options(joinedload(AccessibilityRequest.student))
        .filter(AccessibilityRequest.id == request_id)
        .first()
    )
    if not req:
        raise HTTPException(status_code=404, detail="Accessibility request not found")

    prev = req.status
    req.status = payload.status
    req.reviewed_by_id = admin.id
    req.reviewed_at = utcnow()
    if payload.additional_cost is not None:
        req.additional_cost = payload.additional_cost
    if payload.assigned_vehicle_id is not None:
        req.assigned_vehicle_id = payload.assigned_vehicle_id
    if payload.assigned_instructor_id is not None:
        req.assigned_instructor_id = payload.assigned_instructor_id
    if payload.admin_remarks is not None:
        req.admin_remarks = payload.admin_remarks

    if payload.status == "Approved" and float(req.additional_cost) > 0:
        db.add(
            Invoice(
                invoice_number=f"INV-SC-{utcnow().strftime('%Y%m')}-{uuid.uuid4().hex[:5].upper()}",
                student_id=req.student_id,
                description=f"Accessibility Support: {req.request_category}",
                total_amount=float(req.additional_cost),
                paid_amount=0,
                currency="INR",
                status="Unpaid",
            )
        )
    create_notification(
        db,
        user_id=req.student.user_id,
        event_type="accessibility_request_updated",
        title=f"Special Care Request: {payload.status}",
        message=f"Your request for '{req.request_category}' has been updated to {payload.status}.",
        entity_type="accessibility_request",
        entity_id=req.id,
    )
    log_audit(
        db,
        action="ACCESSIBILITY_REQUEST_REVIEWED",
        entity_type="accessibility_request",
        entity_id=req.id,
        actor=admin,
        previous_value={"status": prev},
        new_value={"status": payload.status, "additional_cost": float(req.additional_cost)},
    )
    db.commit()
    return {"id": str(req.id), "status": req.status}
