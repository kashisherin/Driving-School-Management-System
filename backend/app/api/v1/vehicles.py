from __future__ import annotations

import uuid
from datetime import date, timedelta
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.deps import require_roles
from app.db.base import utcnow
from app.db.session import get_db
from app.models import Instructor, User, Vehicle, VehicleMaintenance
from app.schemas import MaintenanceReportCreate, VehicleCreate, VehicleUpdate
from app.services.audit_service import log_audit

router = APIRouter(prefix="/vehicles", tags=["Vehicles"])


def _vehicle_alerts(v: Vehicle) -> List[dict]:
    alerts = []
    today = date.today()
    warn_cutoff = today + timedelta(days=30)
    checks = [
        ("Insurance", v.insurance_expiry),
        ("Fitness Certificate", v.fitness_expiry),
        ("Pollution Certificate", v.pollution_expiry),
        ("Next Service", v.next_service_date),
    ]
    for label, dt in checks:
        if not dt:
            continue
        if dt < today:
            alerts.append({"type": label, "severity": "expired", "due_date": dt.isoformat(), "message": f"{label} expired on {dt.isoformat()}"})
        elif dt <= warn_cutoff:
            alerts.append({"type": label, "severity": "upcoming", "due_date": dt.isoformat(), "message": f"{label} due on {dt.isoformat()}"})
    return alerts


def _serialize_vehicle(v: Vehicle, instructor_name: str | None = None) -> dict:
    return {
        "id": str(v.id),
        "vehicle_code": v.vehicle_code,
        "name": v.name,
        "registration_number": v.registration_number,
        "category": v.category,
        "transmission": v.transmission,
        "fuel_type": v.fuel_type,
        "status": v.status,
        "odometer_km": v.odometer_km,
        "is_accessible": v.is_accessible,
        "accessibility_features": v.accessibility_features,
        "assigned_instructor_name": instructor_name,
        "insurance_expiry": v.insurance_expiry.isoformat() if v.insurance_expiry else None,
        "fitness_expiry": v.fitness_expiry.isoformat() if v.fitness_expiry else None,
        "pollution_expiry": v.pollution_expiry.isoformat() if v.pollution_expiry else None,
        "last_service_date": v.last_service_date.isoformat() if v.last_service_date else None,
        "next_service_date": v.next_service_date.isoformat() if v.next_service_date else None,
        "gps_device_id": v.gps_device_id,
        "gps_status": "Connected" if v.gps_device_id else "Not connected",
        "alerts": _vehicle_alerts(v),
    }


@router.get("")
def list_vehicles(
    _: User = Depends(require_roles("ADMIN", "INSTRUCTOR")),
    db: Session = Depends(get_db),
):
    vehicles = (
        db.query(Vehicle)
        .filter(Vehicle.deleted_at.is_(None))
        .order_by(Vehicle.vehicle_code.asc())
        .all()
    )
    instructors = (
        db.query(Instructor)
        .options(joinedload(Instructor.user))
        .filter(Instructor.assigned_vehicle_id.isnot(None))
        .all()
    )
    inst_map = {str(i.assigned_vehicle_id): i.user.full_name for i in instructors if i.user}
    return {
        "items": [_serialize_vehicle(v, inst_map.get(str(v.id))) for v in vehicles],
        "total": len(vehicles),
    }


@router.get("/{vehicle_id}")
def get_vehicle_detail(
    vehicle_id: uuid.UUID,
    _: User = Depends(require_roles("ADMIN", "INSTRUCTOR")),
    db: Session = Depends(get_db),
):
    v = (
        db.query(Vehicle)
        .options(joinedload(Vehicle.maintenance_records))
        .filter(Vehicle.id == vehicle_id, Vehicle.deleted_at.is_(None))
        .first()
    )
    if not v:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    inst = (
        db.query(Instructor)
        .options(joinedload(Instructor.user))
        .filter(Instructor.assigned_vehicle_id == v.id)
        .first()
    )
    data = _serialize_vehicle(v, inst.user.full_name if inst and inst.user else None)
    data["maintenance_history"] = [
        {
            "id": str(m.id),
            "report_type": m.report_type,
            "title": m.title,
            "description": m.description,
            "severity": m.severity,
            "cost": float(m.cost) if m.cost is not None else None,
            "fuel_liters": float(m.fuel_liters) if m.fuel_liters is not None else None,
            "service_date": m.service_date.isoformat(),
            "status": m.status,
        }
        for m in sorted(v.maintenance_records, key=lambda x: x.service_date, reverse=True)
    ]
    return data


@router.post("", status_code=status.HTTP_201_CREATED)
def create_vehicle(
    payload: VehicleCreate,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    if db.query(Vehicle).filter(Vehicle.registration_number == payload.registration_number.upper().strip()).first():
        raise HTTPException(status_code=409, detail="Vehicle registration number already exists")
    v = Vehicle(
        vehicle_code=payload.vehicle_code.upper().strip(),
        name=payload.name.strip(),
        registration_number=payload.registration_number.upper().strip(),
        category=payload.category.strip(),
        transmission=payload.transmission,
        fuel_type=payload.fuel_type,
        status=payload.status,
        odometer_km=payload.odometer_km,
        is_accessible=payload.is_accessible,
        accessibility_features=payload.accessibility_features,
        insurance_expiry=payload.insurance_expiry,
        fitness_expiry=payload.fitness_expiry,
        pollution_expiry=payload.pollution_expiry,
        last_service_date=payload.last_service_date,
        next_service_date=payload.next_service_date,
        gps_device_id=payload.gps_device_id,
    )
    db.add(v)
    db.flush()
    log_audit(
        db,
        action="VEHICLE_CREATED",
        entity_type="vehicle",
        entity_id=v.id,
        actor=admin,
        new_value={"registration_number": v.registration_number, "category": v.category},
    )
    db.commit()
    db.refresh(v)
    return _serialize_vehicle(v)


@router.patch("/{vehicle_id}")
def update_vehicle(
    vehicle_id: uuid.UUID,
    payload: VehicleUpdate,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    v = db.query(Vehicle).filter(Vehicle.id == vehicle_id, Vehicle.deleted_at.is_(None)).first()
    if not v:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    prev = {"status": v.status, "next_service_date": str(v.next_service_date)}
    updates = payload.model_dump(exclude_unset=True)
    for k, val in updates.items():
        setattr(v, k, val)
    log_audit(
        db,
        action="VEHICLE_UPDATED",
        entity_type="vehicle",
        entity_id=v.id,
        actor=admin,
        previous_value=prev,
        new_value=updates,
    )
    db.commit()
    db.refresh(v)
    return _serialize_vehicle(v)


@router.post("/{vehicle_id}/maintenance", status_code=201)
def add_maintenance_record(
    vehicle_id: uuid.UUID,
    payload: MaintenanceReportCreate,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    v = db.query(Vehicle).filter(Vehicle.id == vehicle_id, Vehicle.deleted_at.is_(None)).first()
    if not v:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    rec = VehicleMaintenance(
        vehicle_id=v.id,
        reported_by_id=admin.id,
        report_type=payload.report_type,
        title=payload.title.strip(),
        description=payload.description,
        severity=payload.severity,
        cost=payload.cost,
        fuel_liters=payload.fuel_liters,
        service_date=payload.service_date or date.today(),
        status="Open" if payload.report_type in ("Defect", "Incident") else "Completed",
    )
    if payload.report_type == "Maintenance":
        v.last_service_date = rec.service_date
    db.add(rec)
    db.commit()
    return {"id": str(rec.id), "status": rec.status}


@router.delete("/{vehicle_id}")
def delete_vehicle(
    vehicle_id: uuid.UUID,
    admin: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    v = db.query(Vehicle).filter(Vehicle.id == vehicle_id, Vehicle.deleted_at.is_(None)).first()
    if not v:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    v.status = "Unavailable"
    v.deleted_at = utcnow()
    log_audit(db, action="VEHICLE_ARCHIVED", entity_type="vehicle", entity_id=v.id, actor=admin)
    db.commit()
    return {"message": "Vehicle archived"}
