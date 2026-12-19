from __future__ import annotations

import uuid
from datetime import date, time
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field


# --- Auth ---
class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=4, max_length=128)


class RegisterStudentAccountRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    phone: str = Field(min_length=7, max_length=32)
    password: str = Field(min_length=6, max_length=128)
    preferred_language: str = "en"


class RefreshRequest(BaseModel):
    refresh_token: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]


# --- Courses ---
class CourseCreate(BaseModel):
    code: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=3, max_length=160)
    licence_category: str = Field(min_length=2, max_length=40)
    description: Optional[str] = None
    duration_days: int = Field(gt=0, le=365)
    total_sessions: int = Field(gt=0, le=200)
    session_duration_minutes: int = Field(default=60, ge=30, le=180)
    base_fee: float = Field(ge=0)
    additional_charges: float = Field(default=0, ge=0)
    additional_charges_note: Optional[str] = None
    eligibility_info: Optional[str] = None
    features: Optional[str] = None
    available_schedules: Optional[str] = None
    vehicle_category_required: str = Field(min_length=2, max_length=40)
    is_active: bool = True


class CourseUpdate(BaseModel):
    name: Optional[str] = None
    licence_category: Optional[str] = None
    description: Optional[str] = None
    duration_days: Optional[int] = None
    total_sessions: Optional[int] = None
    session_duration_minutes: Optional[int] = None
    base_fee: Optional[float] = None
    additional_charges: Optional[float] = None
    additional_charges_note: Optional[str] = None
    eligibility_info: Optional[str] = None
    features: Optional[str] = None
    available_schedules: Optional[str] = None
    vehicle_category_required: Optional[str] = None
    is_active: Optional[bool] = None


# --- Registrations ---
class RegistrationCreate(BaseModel):
    course_id: uuid.UUID
    applicant_full_name: str = Field(min_length=2, max_length=160)
    applicant_phone: str = Field(min_length=7, max_length=32)
    applicant_dob: Optional[str] = None
    applicant_address: Optional[str] = None
    preferred_language: str = "en"
    preferred_schedule: Optional[str] = None
    confirm: bool = True


class RegistrationActionRequest(BaseModel):
    action: str = Field(pattern="^(Approve|Reject|Request Documents|Under Review|Cancel)$")
    rejection_reason: Optional[str] = None
    admin_notes: Optional[str] = None
    payment_status: Optional[str] = None
    instructor_id: Optional[uuid.UUID] = None
    vehicle_id: Optional[uuid.UUID] = None


# --- AI ---
class AIChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: Optional[uuid.UUID] = None
    language: str = "en"
    agent_type: str = "registration"


# --- Leaves & Slots ---
class StudentLeaveCreate(BaseModel):
    session_id: uuid.UUID
    reason: str = Field(min_length=3, max_length=500)


class LeaveReviewRequest(BaseModel):
    decision: str = Field(pattern="^(Approved|Rejected)$")
    admin_remarks: Optional[str] = None
    replacement_instructor_id: Optional[uuid.UUID] = None


class InstructorLeaveCreate(BaseModel):
    start_date: date
    end_date: date
    reason: str = Field(min_length=3, max_length=500)


class SlotBookRequest(BaseModel):
    time_slot_id: uuid.UUID


class SessionCreate(BaseModel):
    student_id: uuid.UUID
    instructor_id: uuid.UUID
    vehicle_id: Optional[uuid.UUID] = None
    session_date: date
    start_time: time
    end_time: time
    topic: Optional[str] = "Practical Driving Session"
    notes: Optional[str] = None


class SessionCompleteRequest(BaseModel):
    status: str = Field(default="Completed", pattern="^(Completed|Cancelled|No Show)$")
    attendance_status: str = Field(default="Present", pattern="^(Present|Absent|Late)$")
    notes: Optional[str] = None


# --- Evaluations ---
class SkillScoreInput(BaseModel):
    skill_key: str
    score: float = Field(ge=0, le=10)


class EvaluationCreate(BaseModel):
    student_id: uuid.UUID
    session_id: Optional[uuid.UUID] = None
    lesson_date: date
    duration_minutes: int = Field(default=60, ge=15, le=240)
    skills_practised: Optional[str] = None
    scores: List[SkillScoreInput] = Field(min_length=1)
    mistakes_observed: Optional[str] = None
    comments: Optional[str] = None
    recommended_improvement: Optional[str] = None
    lesson_completion_status: str = "Completed"


# --- Vehicles ---
class VehicleCreate(BaseModel):
    vehicle_code: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=2, max_length=120)
    registration_number: str = Field(min_length=4, max_length=40)
    category: str = Field(min_length=2, max_length=40)
    transmission: str = "Manual"
    fuel_type: str = "Petrol"
    status: str = "Available"
    odometer_km: int = Field(default=0, ge=0)
    is_accessible: bool = False
    accessibility_features: Optional[str] = None
    insurance_expiry: Optional[date] = None
    fitness_expiry: Optional[date] = None
    pollution_expiry: Optional[date] = None
    last_service_date: Optional[date] = None
    next_service_date: Optional[date] = None
    gps_device_id: Optional[str] = None


class VehicleUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    transmission: Optional[str] = None
    fuel_type: Optional[str] = None
    status: Optional[str] = None
    odometer_km: Optional[int] = None
    is_accessible: Optional[bool] = None
    accessibility_features: Optional[str] = None
    insurance_expiry: Optional[date] = None
    fitness_expiry: Optional[date] = None
    pollution_expiry: Optional[date] = None
    last_service_date: Optional[date] = None
    next_service_date: Optional[date] = None
    gps_device_id: Optional[str] = None


class MaintenanceReportCreate(BaseModel):
    report_type: str = Field(
        pattern="^(Defect|Fuel|Maintenance|Incident)$"
    )
    title: str = Field(min_length=3, max_length=160)
    description: Optional[str] = None
    severity: str = Field(default="Medium", pattern="^(Low|Medium|High|Critical)$")
    cost: Optional[float] = Field(default=None, ge=0)
    fuel_liters: Optional[float] = Field(default=None, ge=0)
    service_date: Optional[date] = None


# --- Special Care ---
class AccessibilityRequestCreate(BaseModel):
    request_category: str = Field(min_length=3, max_length=80)
    description: str = Field(min_length=5, max_length=1500)
    required_equipment: Optional[str] = None
    equipment_id: Optional[uuid.UUID] = None
    preferred_schedule: Optional[str] = None


class AccessibilityReviewRequest(BaseModel):
    status: str = Field(
        pattern="^(Submitted|Under Review|More Information Required|Approved|Rejected|Completed)$"
    )
    additional_cost: Optional[float] = Field(default=None, ge=0)
    assigned_vehicle_id: Optional[uuid.UUID] = None
    assigned_instructor_id: Optional[uuid.UUID] = None
    admin_remarks: Optional[str] = None


# --- Payments ---
class PaymentRecordCreate(BaseModel):
    invoice_id: uuid.UUID
    amount: float = Field(gt=0)
    payment_method: str = "Manual / Cash"
    transaction_reference: Optional[str] = None
    payment_type: str = Field(default="Payment", pattern="^(Payment|Refund)$")
    notes: Optional[str] = None


class InvoiceCreate(BaseModel):
    student_id: uuid.UUID
    course_id: Optional[uuid.UUID] = None
    description: str = Field(min_length=3, max_length=255)
    total_amount: float = Field(gt=0)
    due_date: Optional[date] = None


# --- Driving Tests ---
class DrivingTestUpsert(BaseModel):
    student_id: uuid.UUID
    instructor_id: Optional[uuid.UUID] = None
    vehicle_id: Optional[uuid.UUID] = None
    test_date: Optional[date] = None
    test_centre: Optional[str] = None
    test_category: str = "LMV"
    status: str = "Scheduled"
    result: Optional[str] = None
    remarks: Optional[str] = None


# --- Admin People Management ---
class StudentCreateAdmin(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    phone: str = Field(min_length=7, max_length=32)
    password: str = Field(default="Welcome@123", min_length=6)
    course_id: Optional[uuid.UUID] = None
    address: Optional[str] = None
    date_of_birth: Optional[date] = None
    registration_status: str = "Approved"
    preferred_time_label: Optional[str] = None


class StudentUpdateAdmin(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    course_id: Optional[uuid.UUID] = None
    registration_status: Optional[str] = None
    assigned_vehicle_id: Optional[uuid.UUID] = None
    preferred_time_label: Optional[str] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class InstructorCreateAdmin(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    phone: str = Field(min_length=7, max_length=32)
    password: str = Field(default="Instructor@123", min_length=6)
    licence_number: str = Field(min_length=4, max_length=64)
    qualifications: Optional[str] = None
    experience_years: int = Field(default=3, ge=0, le=50)
    specializations: Optional[str] = "LMV, Defensive Driving"
    max_students: int = Field(default=5, ge=1, le=5)
    assigned_vehicle_id: Optional[uuid.UUID] = None
    is_accessibility_certified: bool = False


class InstructorUpdateAdmin(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    qualifications: Optional[str] = None
    experience_years: Optional[int] = None
    specializations: Optional[str] = None
    availability_status: Optional[str] = None
    assigned_vehicle_id: Optional[uuid.UUID] = None
    is_accessibility_certified: Optional[bool] = None
    is_active: Optional[bool] = None


class AssignInstructorRequest(BaseModel):
    student_id: uuid.UUID
    instructor_id: uuid.UUID
    reason: Optional[str] = "Admin allocation"


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    preferred_language: Optional[str] = None
    address: Optional[str] = None
    emergency_contact: Optional[str] = None
