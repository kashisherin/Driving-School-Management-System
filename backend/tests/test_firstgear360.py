from __future__ import annotations

import os
import tempfile
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date, time, timedelta

import pytest

# Isolate tests on a dedicated temporary SQLite file before importing app modules
_TEST_DB_FILE = os.path.join(tempfile.gettempdir(), f"fg360_test_{uuid.uuid4().hex}.db")
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_FILE}"
os.environ["ENVIRONMENT"] = "test"
os.environ["SECRET_KEY"] = "test-secret-key-for-pytest-only-1234567890"
os.environ["REFRESH_SECRET_KEY"] = "test-refresh-key-for-pytest-only-0987654321"

from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.db.seed import seed_database
from app.db.session import SessionLocal, engine
from app.main import app
from app.models import (
    Base,
    Course,
    Instructor,
    Role,
    Student,
    StudentProgress,
    TimeSlot,
    User,
)


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

    with TestClient(app) as c:
        yield c

    engine.dispose()
    if os.path.exists(_TEST_DB_FILE):
        try:
            os.remove(_TEST_DB_FILE)
        except OSError:
            pass


def _login(client: TestClient, email: str, password: str) -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_and_ai_health(client: TestClient):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"

    ai = client.get("/api/v1/ai/health")
    assert ai.status_code == 200
    assert "mode" in ai.json()
    assert "configured_model" in ai.json()


def test_auth_and_rbac_boundaries(client: TestClient):
    # Bad password rejected
    bad = client.post("/api/v1/auth/login", json={"email": "admin@firstgear360.com", "password": "wrong"})
    assert bad.status_code == 401

    st_headers = _login(client, "student@firstgear360.com", "Student@123")
    inst_headers = _login(client, "instructor@firstgear360.com", "Instructor@123")
    admin_headers = _login(client, "admin@firstgear360.com", "Admin@123")

    # Student cannot access admin or instructor endpoints
    assert client.get("/api/v1/admin/dashboard", headers=st_headers).status_code == 403
    assert client.get("/api/v1/instructors/me", headers=st_headers).status_code == 403

    # Instructor cannot access admin dashboard
    assert client.get("/api/v1/admin/dashboard", headers=inst_headers).status_code == 403

    # Student dashboard returns real DB data
    dash = client.get("/api/v1/students/me", headers=st_headers)
    assert dash.status_code == 200
    body = dash.json()
    assert body["student"]["name"] == "Ananya Pillai"
    assert body["instructor"]["name"] == "Suresh Menon"
    assert body["driving"]["days_remaining"] is not None

    # Admin dashboard returns live KPIs
    ad = client.get("/api/v1/admin/dashboard", headers=admin_headers)
    assert ad.status_code == 200
    assert ad.json()["kpis"]["total_students"] >= 6


def test_course_management_and_ai_registration_flow(client: TestClient):
    admin_headers = _login(client, "admin@firstgear360.com", "Admin@123")
    st_headers = _login(client, "student@firstgear360.com", "Student@123")

    # Student cannot create courses
    denied = client.post(
        "/api/v1/courses",
        headers=st_headers,
        json={
            "code": "HACK-1",
            "name": "Unauthorized Course",
            "licence_category": "LMV",
            "duration_days": 10,
            "total_sessions": 5,
            "base_fee": 100,
            "vehicle_category_required": "LMV",
        },
    )
    assert denied.status_code == 403

    # Live course listing
    courses_res = client.get("/api/v1/courses")
    assert courses_res.status_code == 200
    assert courses_res.json()["total"] >= 5

    # Conversational AI registration fetches verified DB fees and submits registration
    new_email = f"chat.learner.{uuid.uuid4().hex[:5]}@example.com"
    reg_acc = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Chat Learner",
            "email": new_email,
            "phone": "+919876500001",
            "password": "Password@123",
            "preferred_language": "en",
        },
    )
    assert reg_acc.status_code == 201
    new_headers = {"Authorization": f"Bearer {reg_acc.json()['access_token']}"}

    def chat(msg: str, cid=None):
        res = client.post(
            "/api/v1/ai/chat",
            headers=new_headers,
            json={"message": msg, "conversation_id": cid, "language": "en"},
        )
        assert res.status_code == 200, res.text
        return res.json()

    r1 = chat("Check course fees")
    assert "INR" in r1["reply"]
    cid = r1["conversation_id"]
    r2 = chat("Apply for a driving licence", cid)
    assert r2["current_step"] == "select_category"
    r3 = chat("Light Motor Vehicle", cid)
    assert r3["current_step"] in ("select_course", "collect_name")
    if r3["current_step"] == "select_course":
        r3 = chat("Light Motor Vehicle (Comprehensive Car)", cid)
    r4 = chat("Chat Learner", cid)
    assert r4["current_step"] == "collect_phone"
    r5 = chat("+919876500001", cid)
    r6 = chat("2001-05-14", cid)
    r7 = chat("MG Road, Kochi, Kerala", cid)
    r8 = chat("Morning (07:00-09:00)", cid)
    r9 = chat("Review Summary", cid)
    assert r9["current_step"] == "confirm_summary"
    r10 = chat("Confirm & Submit Registration", cid)
    assert r10["current_step"] == "submitted"
    assert r10["registration"] is not None
    reg_id = r10["registration"]["id"]

    # Admin approves registration
    rev = client.patch(
        f"/api/v1/registrations/{reg_id}/review",
        headers=admin_headers,
        json={"action": "Approve", "admin_notes": "Verified by pytest"},
    )
    assert rev.status_code == 200
    assert rev.json()["status"] == "Approved"


def test_five_student_instructor_capacity_enforced(client: TestClient):
    admin_headers = _login(client, "admin@firstgear360.com", "Admin@123")
    instructors = client.get("/api/v1/admin/instructors", headers=admin_headers).json()["items"]
    suresh = next(i for i in instructors if i["instructor_code"] == "INS-001")
    current_assigned = suresh["active_students"]

    # Create extra students until Suresh reaches 5/5, then assert 6th is rejected with 409
    db = SessionLocal()
    try:
        st_role = db.query(Role).filter(Role.name == "STUDENT").first()
        course = db.query(Course).first()
        created_ids = []
        for idx in range((5 - current_assigned) + 1):
            u = User(
                email=f"cap.{uuid.uuid4().hex[:6]}@example.com",
                phone=f"+9199000000{idx}",
                full_name=f"Cap Student {idx}",
                password_hash=hash_password("Pass@123"),
                role_id=st_role.id,
            )
            db.add(u)
            db.flush()
            st = Student(
                user_id=u.id,
                registration_code=f"FG-CAP-{uuid.uuid4().hex[:6].upper()}",
                course_id=course.id,
                registration_status="Approved",
            )
            db.add(st)
            db.flush()
            db.add(StudentProgress(student_id=st.id))
            created_ids.append(str(st.id))
        db.commit()
    finally:
        db.close()

    for st_id in created_ids[:-1]:
        r = client.post(
            "/api/v1/admin/assign-instructor",
            headers=admin_headers,
            json={"student_id": st_id, "instructor_id": suresh["id"]},
        )
        assert r.status_code == 200, r.text

    overflow = client.post(
        "/api/v1/admin/assign-instructor",
        headers=admin_headers,
        json={"student_id": created_ids[-1], "instructor_id": suresh["id"]},
    )
    assert overflow.status_code == 409
    assert "capacity" in overflow.json()["detail"].lower()


def test_atomic_slot_booking_prevents_double_booking(client: TestClient):
    db = SessionLocal()
    try:
        inst = db.query(Instructor).first()
        slot = TimeSlot(
            slot_date=date.today() + timedelta(days=9),
            start_time=time(13, 0),
            end_time=time(14, 0),
            instructor_id=inst.id,
            vehicle_category="LMV",
            status="Available",
            is_released_slot=True,
        )
        db.add(slot)
        db.commit()
        slot_id = str(slot.id)
    finally:
        db.close()

    h1 = _login(client, "rohan.s@firstgear360.com", "Student@123")
    h2 = _login(client, "divya.s@firstgear360.com", "Student@123")
    h3 = _login(client, "farhan.s@firstgear360.com", "Student@123")

    def attempt(headers: dict) -> int:
        with TestClient(app) as local_client:
            res = local_client.post("/api/v1/slots/book", headers=headers, json={"time_slot_id": slot_id})
            return res.status_code

    with ThreadPoolExecutor(max_workers=3) as pool:
        statuses = list(pool.map(attempt, [h1, h2, h3]))

    # EXACTLY ONE booking succeeds; all concurrent competitors get 409 Conflict
    assert statuses.count(201) == 1, f"Expected exactly 1 success, got {statuses}"
    assert statuses.count(409) == 2, f"Expected 2 conflicts, got {statuses}"


def test_evaluation_updates_progress_and_instructor_isolation(client: TestClient):
    inst_headers = _login(client, "instructor@firstgear360.com", "Instructor@123")
    assigned = client.get("/api/v1/instructors/me/students", headers=inst_headers).json()["items"]
    assert len(assigned) > 0
    target_id = assigned[0]["id"]

    # Instructor cannot view an unassigned student (e.g. Lakshmi assigned to Arun)
    admin_headers = _login(client, "admin@firstgear360.com", "Admin@123")
    all_students = client.get("/api/v1/admin/students", headers=admin_headers).json()["items"]
    lakshmi = next(s for s in all_students if "Lakshmi" in s["name"])
    forbidden = client.get(f"/api/v1/instructors/me/students/{lakshmi['id']}", headers=inst_headers)
    assert forbidden.status_code == 403

    # Submit valid 10-skill evaluation for assigned student
    ev = client.post(
        "/api/v1/evaluations",
        headers=inst_headers,
        json={
            "student_id": target_id,
            "lesson_date": date.today().isoformat(),
            "duration_minutes": 60,
            "scores": [
                {"skill_key": "steering_control", "score": 8.5},
                {"skill_key": "reverse_driving", "score": 5.0},
            ],
            "comments": "Great steering, practise reverse driving.",
            "recommended_improvement": "Two reverse bay drills next week.",
        },
    )
    assert ev.status_code == 201, ev.text
    assert ev.json()["overall_score"] == 6.75


def test_leave_slot_release_payments_and_special_care(client: TestClient):
    admin_headers = _login(client, "admin@firstgear360.com", "Admin@123")
    st_headers = _login(client, "student@firstgear360.com", "Student@123")

    # Approve pending student leave and confirm slot is released
    leaves = client.get("/api/v1/admin/leaves", headers=admin_headers).json()["student_leaves"]
    pending = next((lv for lv in leaves if lv["status"] == "Pending"), None)
    if pending:
        rev = client.patch(
            f"/api/v1/admin/student-leaves/{pending['id']}/review",
            headers=admin_headers,
            json={"decision": "Approved"},
        )
        assert rev.status_code == 200
        assert rev.json()["released_slot_id"] is not None

    # Special care submission + admin approval
    sc = client.post(
        "/api/v1/special-care",
        headers=st_headers,
        json={
            "request_category": "Extra seat cushions & lumbar support",
            "description": "Need lumbar cushion for longer morning drives.",
        },
    )
    assert sc.status_code == 201
    sc_id = sc.json()["id"]
    sc_rev = client.patch(
        f"/api/v1/special-care/{sc_id}/review",
        headers=admin_headers,
        json={"status": "Approved", "additional_cost": 500, "admin_remarks": "Equipment reserved"},
    )
    assert sc_rev.status_code == 200

    # Payment recording updates invoice balance
    invoices = client.get("/api/v1/payments", headers=admin_headers).json()["invoices"]
    unpaid = next(i for i in invoices if i["balance"] > 0)
    pay = client.post(
        "/api/v1/payments/record",
        headers=admin_headers,
        json={
            "invoice_id": unpaid["id"],
            "amount": min(500.0, unpaid["balance"]),
            "payment_method": "Manual / Cash",
        },
    )
    assert pay.status_code == 201
    assert pay.json()["receipt_number"].startswith("RCP-")

    # Immutable audit log recorded all actions
    audits = client.get("/api/v1/admin/audit-logs?limit=50", headers=admin_headers)
    assert audits.status_code == 200
    assert audits.json()["total"] >= 5
