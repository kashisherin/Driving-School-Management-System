from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.deps import require_roles
from app.db.base import utcnow
from app.db.session import get_db
from app.models import CourseRegistration, Invoice, Payment, Student, User
from app.schemas import InvoiceCreate, PaymentRecordCreate
from app.services.audit_service import log_audit
from app.services.notification_service import create_notification

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.get("")
def list_payments_admin(
    _: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    invoices = (
        db.query(Invoice)
        .options(joinedload(Invoice.student).joinedload(Student.user))
        .order_by(Invoice.created_at.desc())
        .all()
    )
    payments = (
        db.query(Payment)
        .options(joinedload(Payment.student).joinedload(Student.user))
        .order_by(Payment.paid_at.desc())
        .all()
    )
    total_billed = sum(float(i.total_amount) for i in invoices)
    total_collected = sum(float(i.paid_amount) for i in invoices)
    return {
        "provider": settings.PAYMENT_PROVIDER,
        "online_gateway_configured": settings.PAYMENT_PROVIDER != "manual",
        "summary": {
            "total_billed": round(total_billed, 2),
            "total_collected": round(total_collected, 2),
            "outstanding": round(max(0.0, total_billed - total_collected), 2),
            "currency": settings.DEFAULT_CURRENCY,
        },
        "invoices": [
            {
                "id": str(i.id),
                "invoice_number": i.invoice_number,
                "student_id": str(i.student_id),
                "student_name": i.student.user.full_name if i.student and i.student.user else None,
                "registration_code": i.student.registration_code if i.student else None,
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
                "student_name": p.student.user.full_name if p.student and p.student.user else None,
                "amount": float(p.amount),
                "payment_method": p.payment_method,
                "provider": p.provider,
                "payment_type": p.payment_type,
                "transaction_reference": p.transaction_reference,
                "status": p.status,
                "paid_at": p.paid_at.isoformat(),
                "notes": p.notes,
            }
            for p in payments
        ],
    }


@router.post("/invoices", status_code=status.HTTP_201_CREATED)
def create_invoice(
    payload: InvoiceCreate,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    student = db.query(Student).filter(Student.id == payload.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    inv = Invoice(
        invoice_number=f"INV-{utcnow().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}",
        student_id=student.id,
        course_id=payload.course_id,
        description=payload.description.strip(),
        total_amount=payload.total_amount,
        paid_amount=0,
        currency=settings.DEFAULT_CURRENCY,
        status="Unpaid",
        due_date=payload.due_date,
    )
    db.add(inv)
    db.flush()
    log_audit(
        db,
        action="INVOICE_CREATED",
        entity_type="invoice",
        entity_id=inv.id,
        actor=admin,
        new_value={"invoice_number": inv.invoice_number, "total": float(inv.total_amount)},
    )
    db.commit()
    return {"id": str(inv.id), "invoice_number": inv.invoice_number, "status": inv.status}


@router.post("/record", status_code=status.HTTP_201_CREATED)
def record_payment(
    payload: PaymentRecordCreate,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    invoice = (
        db.query(Invoice)
        .options(joinedload(Invoice.student))
        .filter(Invoice.id == payload.invoice_id)
        .first()
    )
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    prev_paid = float(invoice.paid_amount)
    if payload.payment_type == "Refund":
        if payload.amount > prev_paid:
            raise HTTPException(status_code=400, detail="Refund cannot exceed amount already paid")
        invoice.paid_amount = prev_paid - payload.amount
    else:
        invoice.paid_amount = prev_paid + payload.amount

    if float(invoice.paid_amount) >= float(invoice.total_amount):
        invoice.status = "Paid"
    elif float(invoice.paid_amount) > 0:
        invoice.status = "Partial"
    else:
        invoice.status = "Unpaid"

    payment = Payment(
        receipt_number=f"RCP-{utcnow().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}",
        invoice_id=invoice.id,
        student_id=invoice.student_id,
        amount=payload.amount,
        payment_method=payload.payment_method,
        provider=settings.PAYMENT_PROVIDER,
        transaction_reference=payload.transaction_reference,
        payment_type=payload.payment_type,
        status="Completed",
        paid_at=utcnow(),
        recorded_by_id=admin.id,
        notes=payload.notes,
    )
    db.add(payment)

    # Sync registration payment status
    latest_reg = (
        db.query(CourseRegistration)
        .filter(CourseRegistration.student_id == invoice.student_id)
        .order_by(CourseRegistration.created_at.desc())
        .first()
    )
    if latest_reg:
        latest_reg.payment_status = invoice.status

    create_notification(
        db,
        user_id=invoice.student.user_id,
        event_type="payment_received" if payload.payment_type == "Payment" else "payment_refunded",
        title=f"{payload.payment_type} Recorded",
        message=(
            f"INR {payload.amount:,.2f} {payload.payment_type.lower()} recorded "
            f"(Receipt {payment.receipt_number}). Invoice status: {invoice.status}."
        ),
        entity_type="payment",
        entity_id=payment.id,
    )
    log_audit(
        db,
        action="PAYMENT_RECORDED",
        entity_type="payment",
        entity_id=payment.id,
        actor=admin,
        previous_value={"paid_amount": prev_paid},
        new_value={"paid_amount": float(invoice.paid_amount), "status": invoice.status, "type": payload.payment_type},
    )
    db.commit()
    return {
        "id": str(payment.id),
        "receipt_number": payment.receipt_number,
        "invoice_status": invoice.status,
        "paid_amount": float(invoice.paid_amount),
        "balance": max(0.0, float(invoice.total_amount) - float(invoice.paid_amount)),
    }
