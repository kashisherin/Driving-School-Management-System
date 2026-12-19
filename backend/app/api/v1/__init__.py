from fastapi import APIRouter

from app.api.v1 import (
    admin,
    ai,
    auth,
    courses,
    evaluations,
    instructors,
    leaves_and_slots,
    notifications,
    payments,
    registrations,
    special_care,
    students,
    vehicles,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(courses.router)
api_router.include_router(registrations.router)
api_router.include_router(students.router)
api_router.include_router(leaves_and_slots.router)
api_router.include_router(instructors.router)
api_router.include_router(evaluations.router)
api_router.include_router(vehicles.router)
api_router.include_router(special_care.router)
api_router.include_router(payments.router)
api_router.include_router(notifications.router)
api_router.include_router(ai.router)
api_router.include_router(admin.router)
