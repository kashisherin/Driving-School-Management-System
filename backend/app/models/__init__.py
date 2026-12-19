from app.db.base import Base
from app.models.accessibility import AccessibilityEquipment, AccessibilityRequest
from app.models.course import Course, CourseRegistration, RegistrationDocument
from app.models.evaluation import Evaluation, EvaluationScore, StudentProgress
from app.models.finance import DrivingTest, Invoice, Payment
from app.models.fleet import Vehicle, VehicleDocument, VehicleMaintenance
from app.models.people import Instructor, InstructorAssignment, Student
from app.models.scheduling import (
    Attendance,
    DrivingSession,
    InstructorLeave,
    SlotBooking,
    StudentLeave,
    TimeSlot,
)
from app.models.system import AIConversation, AIMessage, AuditLog, Notification
from app.models.user import Role, User

__all__ = [
    "Base",
    "Role",
    "User",
    "Student",
    "Instructor",
    "InstructorAssignment",
    "Vehicle",
    "VehicleMaintenance",
    "VehicleDocument",
    "Course",
    "CourseRegistration",
    "RegistrationDocument",
    "TimeSlot",
    "DrivingSession",
    "Attendance",
    "StudentLeave",
    "InstructorLeave",
    "SlotBooking",
    "Evaluation",
    "EvaluationScore",
    "StudentProgress",
    "AccessibilityEquipment",
    "AccessibilityRequest",
    "Invoice",
    "Payment",
    "DrivingTest",
    "Notification",
    "AuditLog",
    "AIConversation",
    "AIMessage",
]
