from __future__ import annotations

import logging
from datetime import date, time, timedelta

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.base import utcnow
from app.models import (
    AccessibilityEquipment,
    AccessibilityRequest,
    Course,
    CourseRegistration,
    DrivingSession,
    DrivingTest,
    Evaluation,
    EvaluationScore,
    Instructor,
    InstructorAssignment,
    InstructorLeave,
    Invoice,
    Notification,
    Payment,
    Role,
    Student,
    StudentLeave,
    TimeSlot,
    User,
    Vehicle,
    VehicleMaintenance,
)
from app.services.audit_service import log_audit
from app.services.progress_service import SKILLS_CATALOG, recalculate_student_progress

logger = logging.getLogger(__name__)


def seed_database(db: Session) -> None:
    """Idempotent seed script for realistic FirstGear 360 demo data."""
    if db.query(Role).count() > 0:
        logger.info("Database already seeded — skipping.")
        return

    logger.info("Seeding FirstGear 360 database with realistic demonstration data...")

    # 1. Roles
    role_admin = Role(name="ADMIN", description="School administrator with full operational access")
    role_instructor = Role(name="INSTRUCTOR", description="Driving instructor managing assigned students")
    role_student = Role(name="STUDENT", description="Enrolled or prospective driving school student")
    db.add_all([role_admin, role_instructor, role_student])
    db.flush()

    today = date.today()

    # 2. Courses (verified DB catalog read by AI assistant)
    c_mcwog = Course(
        code="MCWOG-15",
        name="Two-Wheeler Without Gear (Scooter)",
        licence_category="MCWOG",
        description="Structured balance, braking, and urban traffic mastery for gearless scooters.",
        duration_days=15,
        total_sessions=12,
        session_duration_minutes=45,
        base_fee=4500,
        additional_charges=800,
        additional_charges_note="Learner licence & track fee",
        eligibility_info="Minimum age 16 (with guardian consent) or 18 years; valid ID & address proof.",
        features="Closed-track balance drills, traffic rules orientation, mock RTO figure-8 test.",
        available_schedules="Morning (07:00-09:00), Afternoon (15:00-17:00), Evening (17:00-19:00)",
        vehicle_category_required="2W-Auto",
    )
    c_mcwg = Course(
        code="MCWG-20",
        name="Two-Wheeler With Gear (Motorcycle)",
        licence_category="MCWG",
        description="Manual clutch, gear shifting, emergency braking, and highway safety for motorcycles.",
        duration_days=20,
        total_sessions=16,
        session_duration_minutes=45,
        base_fee=5800,
        additional_charges=900,
        additional_charges_note="Learner licence & track fee",
        eligibility_info="Minimum age 18 years; valid ID, address proof, and Form 1 medical self-declaration.",
        features="Clutch bite-point training, hill starts, defensive cornering, RTO figure-8 prep.",
        available_schedules="Morning (06:30-08:30), Evening (16:30-18:30)",
        vehicle_category_required="2W-Manual",
    )
    c_lmv = Course(
        code="LMV-30",
        name="Light Motor Vehicle (Comprehensive Car)",
        licence_category="LMV",
        description="Complete practical car training from vehicle controls to city traffic, reverse parking, and RTO test prep.",
        duration_days=30,
        total_sessions=20,
        session_duration_minutes=60,
        base_fee=12500,
        additional_charges=1500,
        additional_charges_note="RTO test fee & learner documentation",
        eligibility_info="Minimum age 18 years; valid ID proof, address proof, passport photo.",
        features="Dual-control training car, H-track & parallel parking, slope starts, night driving intro, mock RTO test.",
        available_schedules="Morning (07:00-09:00), Mid-Morning (09:30-11:30), Afternoon (14:00-16:00), Evening (17:00-19:00)",
        vehicle_category_required="LMV",
    )
    c_hmv = Course(
        code="HMV-45",
        name="Transport / Heavy Vehicle Training",
        licence_category="HMV",
        description="Commercial and heavy vehicle manoeuvring, load safety, air-brake systems, and regulatory compliance.",
        duration_days=45,
        total_sessions=30,
        session_duration_minutes=60,
        base_fee=22000,
        additional_charges=2500,
        additional_charges_note="Medical certificate & commercial test fee",
        eligibility_info="Minimum age 20 years; existing LMV licence held for at least 1 year.",
        features="Heavy yard manoeuvring, wide-turn clearance, commercial road regulations.",
        available_schedules="Morning (07:00-10:00), Afternoon (13:00-16:00)",
        vehicle_category_required="HMV",
    )
    c_combo = Course(
        code="COMBO-LMV-2W",
        name="Multiple Category Combo (LMV + Two-Wheeler)",
        licence_category="LMV + MCWG",
        description="Combined training package covering both Light Motor Vehicle and geared Two-Wheeler categories.",
        duration_days=40,
        total_sessions=28,
        session_duration_minutes=60,
        base_fee=16500,
        additional_charges=1800,
        additional_charges_note="Combined RTO application fee",
        eligibility_info="Minimum age 18 years; valid ID, address proof, and passport photographs.",
        features="Dual-category instructor pairing, flexible slots, mock tests for both tracks.",
        available_schedules="Morning (07:00-09:30), Evening (16:30-19:00)",
        vehicle_category_required="LMV",
    )
    db.add_all([c_mcwog, c_mcwg, c_lmv, c_hmv, c_combo])
    db.flush()

    # 3. Vehicles
    v1 = Vehicle(
        vehicle_code="VEH-001",
        name="Maruti Swift Dual-Control",
        registration_number="KL-07-CX-4412",
        category="LMV",
        transmission="Manual",
        fuel_type="Petrol",
        status="In Use",
        odometer_km=38420,
        insurance_expiry=today + timedelta(days=142),
        fitness_expiry=today + timedelta(days=310),
        pollution_expiry=today + timedelta(days=68),
        last_service_date=today - timedelta(days=45),
        next_service_date=today + timedelta(days=22),
    )
    v2 = Vehicle(
        vehicle_code="VEH-002",
        name="Hyundai Grand i10 Nios (Accessible)",
        registration_number="KL-07-CY-8820",
        category="LMV",
        transmission="Automatic",
        fuel_type="Petrol",
        status="Available",
        odometer_km=21910,
        is_accessible=True,
        accessibility_features="Hand-operated brake/accelerator lever, steering spinner knob, pedal extensions, extra lumbar cushion.",
        insurance_expiry=today + timedelta(days=205),
        fitness_expiry=today + timedelta(days=280),
        pollution_expiry=today + timedelta(days=19),
        last_service_date=today - timedelta(days=60),
        next_service_date=today + timedelta(days=40),
    )
    v3 = Vehicle(
        vehicle_code="VEH-003",
        name="Honda Shine 125 Trainer",
        registration_number="KL-07-DA-1109",
        category="2W-Manual",
        transmission="Manual",
        fuel_type="Petrol",
        status="Available",
        odometer_km=14650,
        insurance_expiry=today + timedelta(days=90),
        fitness_expiry=today + timedelta(days=365),
        pollution_expiry=today + timedelta(days=120),
        last_service_date=today - timedelta(days=30),
        next_service_date=today + timedelta(days=60),
    )
    v4 = Vehicle(
        vehicle_code="VEH-004",
        name="Honda Activa 6G",
        registration_number="KL-07-DB-2940",
        category="2W-Auto",
        transmission="Automatic",
        fuel_type="Petrol",
        status="Available",
        odometer_km=11200,
        insurance_expiry=today + timedelta(days=12),
        fitness_expiry=today + timedelta(days=260),
        pollution_expiry=today + timedelta(days=85),
        last_service_date=today - timedelta(days=50),
        next_service_date=today + timedelta(days=10),
    )
    v5 = Vehicle(
        vehicle_code="VEH-005",
        name="Tata Tiago Dual-Control",
        registration_number="KL-07-DC-5571",
        category="LMV",
        transmission="Manual",
        fuel_type="CNG",
        status="Maintenance",
        odometer_km=52110,
        insurance_expiry=today + timedelta(days=160),
        fitness_expiry=today + timedelta(days=210),
        pollution_expiry=today - timedelta(days=4),
        last_service_date=today - timedelta(days=90),
        next_service_date=today - timedelta(days=2),
    )
    db.add_all([v1, v2, v3, v4, v5])
    db.flush()

    db.add(
        VehicleMaintenance(
            vehicle_id=v5.id,
            report_type="Maintenance",
            title="Clutch Plate Inspection & Brake Pad Replacement",
            description="Scheduled wear replacement on dual-control pedal linkage.",
            severity="High",
            cost=6850,
            service_date=today - timedelta(days=1),
            status="Open",
        )
    )

    # 4. Admin User
    admin_user = User(
        email="admin@firstgear360.com",
        phone="+91 98470 10001",
        full_name="Rajesh Nair",
        password_hash=hash_password("Admin@123"),
        role_id=role_admin.id,
        preferred_language="en",
    )
    db.add(admin_user)
    db.flush()

    # 5. Instructors
    inst_users_data = [
        ("instructor@firstgear360.com", "Suresh Menon", "+91 98470 20001", "INS-001", "KL07-2011-004921", "LMV, Defensive Driving, RTO Track Prep", 12, v1, True),
        ("meera.inst@firstgear360.com", "Meera Krishnan", "+91 98470 20002", "INS-002", "KL07-2015-008812", "LMV, Automatic & Accessible Driving", 9, v2, True),
        ("arun.inst@firstgear360.com", "Arun Varghese", "+91 98470 20003", "INS-003", "KL07-2018-012440", "MCWG, MCWOG, Highway Safety", 6, v3, False),
    ]
    instructors: list[Instructor] = []
    for email, name, phone, code, lic, spec, yrs, veh, acc in inst_users_data:
        u = User(
            email=email,
            phone=phone,
            full_name=name,
            password_hash=hash_password("Instructor@123"),
            role_id=role_instructor.id,
            preferred_language="en",
        )
        db.add(u)
        db.flush()
        inst = Instructor(
            user_id=u.id,
            instructor_code=code,
            licence_number=lic,
            qualifications="Certified Motor Driving Instructor (Kerala MVD)",
            experience_years=yrs,
            specializations=spec,
            max_students=5,
            availability_status="Available",
            assigned_vehicle_id=veh.id,
            is_accessibility_certified=acc,
        )
        db.add(inst)
        db.flush()
        instructors.append(inst)

    # 6. Students
    students_data = [
        ("student@firstgear360.com", "Ananya Pillai", "+91 98470 30001", "FG-202612-0001", c_lmv, instructors[0], v1, "Approved", "Morning (07:00-08:00)", "Kakkanad, Kochi", 8, 9500),
        ("rohan.s@firstgear360.com", "Rohan Thomas", "+91 98470 30002", "FG-202612-0002", c_lmv, instructors[0], v1, "Approved", "Morning (08:30-09:30)", "Edappally, Kochi", 5, 14000),
        ("divya.s@firstgear360.com", "Divya Menon", "+91 98470 30003", "FG-202612-0003", c_lmv, instructors[0], v1, "Approved", "Afternoon (14:00-15:00)", "Palarivattom, Kochi", 3, 7000),
        ("farhan.s@firstgear360.com", "Farhan K.", "+91 98470 30004", "FG-202612-0004", c_lmv, instructors[1], v2, "Approved", "Mid-Morning (10:00-11:00)", "Kaloor, Kochi", 4, 14000),
        ("lakshmi.s@firstgear360.com", "Lakshmi Nair", "+91 98470 30005", "FG-202612-0005", c_mcwg, instructors[2], v3, "Approved", "Evening (17:00-18:00)", "Thrippunithura, Kochi", 6, 6700),
        ("akhil.s@firstgear360.com", "Akhil Raj", "+91 98470 30006", "FG-202612-0006", c_mcwog, None, None, "Submitted", "Evening (17:00-18:00)", "Aluva, Kochi", 0, 0),
    ]
    students: list[Student] = []
    for idx, (email, name, phone, code, course, inst, veh, reg_stat, slot_lbl, addr, completed_n, paid_amt) in enumerate(students_data):
        u = User(
            email=email,
            phone=phone,
            full_name=name,
            password_hash=hash_password("Student@123"),
            role_id=role_student.id,
            preferred_language="en",
        )
        db.add(u)
        db.flush()
        st = Student(
            user_id=u.id,
            registration_code=code,
            date_of_birth=date(2000 + idx, (idx % 11) + 1, 12 + idx),
            address=addr,
            emergency_contact="+91 98470 9000" + str(idx),
            course_id=course.id,
            preferred_time_label=slot_lbl,
            registration_status=reg_stat,
            assigned_vehicle_id=veh.id if veh else None,
        )
        db.add(st)
        db.flush()
        students.append(st)

        total_fee = float(course.base_fee) + float(course.additional_charges)
        reg_status = reg_stat
        db.add(
            CourseRegistration(
                registration_number=code,
                student_id=st.id,
                course_id=course.id,
                status=reg_status,
                applicant_full_name=name,
                applicant_phone=phone,
                applicant_dob=st.date_of_birth.isoformat() if st.date_of_birth else None,
                applicant_address=addr,
                preferred_language="en",
                preferred_schedule=slot_lbl,
                total_fee=total_fee,
                payment_status="Paid" if paid_amt >= total_fee else ("Partial" if paid_amt > 0 else "Pending"),
                submitted_at=utcnow() - timedelta(days=35 - idx * 5),
                reviewed_by_id=admin_user.id if reg_status == "Approved" else None,
                reviewed_at=utcnow() - timedelta(days=32 - idx * 5) if reg_status == "Approved" else None,
            )
        )

        inv_status = "Paid" if paid_amt >= total_fee else ("Partial" if paid_amt > 0 else "Unpaid")
        inv = Invoice(
            invoice_number=f"INV-202612-{idx + 1:04d}",
            student_id=st.id,
            course_id=course.id,
            description=f"Course Fee: {course.name} ({course.code})",
            total_amount=total_fee,
            paid_amount=paid_amt,
            currency="INR",
            status=inv_status,
            due_date=today + timedelta(days=15),
        )
        db.add(inv)
        db.flush()
        if paid_amt > 0:
            db.add(
                Payment(
                    receipt_number=f"RCP-202612-{idx + 1:04d}",
                    invoice_id=inv.id,
                    student_id=st.id,
                    amount=paid_amt,
                    payment_method="UPI / Bank Transfer (Manual Verified)",
                    provider="manual",
                    transaction_reference=f"TXN-FG-{10040 + idx}",
                    payment_type="Payment",
                    status="Completed",
                    paid_at=utcnow() - timedelta(days=28 - idx * 3),
                    recorded_by_id=admin_user.id,
                )
            )

        if inst:
            db.add(
                InstructorAssignment(
                    student_id=st.id,
                    instructor_id=inst.id,
                    assigned_by_id=admin_user.id,
                    assigned_at=utcnow() - timedelta(days=30 - idx * 3),
                    is_active=True,
                    reason="Initial course allocation",
                )
            )

            # Completed sessions
            for s_i in range(completed_n):
                db.add(
                    DrivingSession(
                        student_id=st.id,
                        instructor_id=inst.id,
                        vehicle_id=veh.id if veh else None,
                        session_date=today - timedelta(days=(completed_n - s_i) * 2),
                        start_time=time(7 + (idx % 3), 0),
                        end_time=time(8 + (idx % 3), 0),
                        duration_minutes=60,
                        lesson_number=s_i + 1,
                        topic=[
                            "Cockpit Drill & Basic Controls",
                            "Clutch Bite Point & First Gear",
                            "Straight Line Steering & Braking",
                            "Lane Discipline & Mirror Checks",
                            "Urban Traffic Navigation",
                            "H-Track & Parallel Parking",
                            "Hill Start & Slope Control",
                            "Reverse Manoeuvres",
                        ][s_i % 8],
                        status="Completed",
                        completed_at=utcnow() - timedelta(days=(completed_n - s_i) * 2),
                    )
                )

            # Upcoming sessions
            topics = ["Reverse Parallel Parking", "Highway Merging", "Mock RTO H-Track", "City Rush-Hour Drill"]
            for u_i in range(3):
                db.add(
                    DrivingSession(
                        student_id=st.id,
                        instructor_id=inst.id,
                        vehicle_id=veh.id if veh else None,
                        session_date=today + timedelta(days=1 + u_i * 2),
                        start_time=time(7 + (idx % 3), 0),
                        end_time=time(8 + (idx % 3), 0),
                        duration_minutes=60,
                        lesson_number=completed_n + u_i + 1,
                        topic=topics[u_i % len(topics)],
                        status="Scheduled",
                    )
                )

    db.flush()

    # 7. Rich 10-skill evaluations for Ananya (students[0]) and others
    ananya_eval_series = [
        (today - timedelta(days=14), [6.0, 5.5, 5.0, 6.5, 6.0, 6.0, 7.0, 4.5, 4.0, 6.5], "Stalled once at incline junction; rushed reverse turn.", "Focus on smooth clutch release and mirror sweep before reversing."),
        (today - timedelta(days=9), [7.0, 6.8, 6.5, 7.2, 7.0, 6.8, 7.5, 5.5, 5.0, 7.0], "Slightly wide entry into parallel bay.", "Practice alignment reference points for reverse parking."),
        (today - timedelta(days=4), [8.2, 7.5, 7.2, 8.0, 7.8, 7.5, 8.4, 6.2, 5.8, 7.8], "Hesitated briefly during reverse parking angle check.", "Steering control improved steadily; complete two focused reverse parking sessions."),
    ]
    for ev_date, vals, mistake, rec in ananya_eval_series:
        avg = round(sum(vals) / len(vals), 2)
        ev = Evaluation(
            student_id=students[0].id,
            instructor_id=instructors[0].id,
            lesson_date=ev_date,
            duration_minutes=60,
            skills_practised="City driving, clutch modulation, parking manoeuvres",
            overall_score=avg,
            mistakes_observed=mistake,
            comments="Consistent composure in traffic; gaining strong road awareness.",
            recommended_improvement=rec,
            lesson_completion_status="Completed",
        )
        db.add(ev)
        db.flush()
        for sk, val in zip(SKILLS_CATALOG, vals):
            db.add(EvaluationScore(evaluation_id=ev.id, skill_key=sk["key"], skill_label=sk["label"], score=val))

    for st_obj, inst_obj, base_score in [(students[1], instructors[0], 7.4), (students[3], instructors[1], 7.8), (students[4], instructors[2], 8.1)]:
        ev = Evaluation(
            student_id=st_obj.id,
            instructor_id=inst_obj.id,
            lesson_date=today - timedelta(days=3),
            duration_minutes=60,
            skills_practised="Control drills and urban intersections",
            overall_score=base_score,
            comments="Good attentiveness and lane discipline.",
            recommended_improvement="Maintain early mirror checks before lane changes.",
            lesson_completion_status="Completed",
        )
        db.add(ev)
        db.flush()
        for idx_s, sk in enumerate(SKILLS_CATALOG):
            score_val = min(9.5, max(5.0, round(base_score + ((idx_s % 3) - 1) * 0.6, 1)))
            db.add(EvaluationScore(evaluation_id=ev.id, skill_key=sk["key"], skill_label=sk["label"], score=score_val))

    db.flush()

    # 8. Driving Tests
    db.add(
        DrivingTest(
            student_id=students[0].id,
            instructor_id=instructors[0].id,
            vehicle_id=v1.id,
            test_date=today + timedelta(days=18),
            test_centre="Ernakulam RTO Ground, Kakkanad",
            test_category="LMV",
            status="Scheduled",
            remarks="Mock test cleared for road section; complete reverse parking polish.",
        )
    )
    db.add(
        DrivingTest(
            student_id=students[4].id,
            instructor_id=instructors[2].id,
            vehicle_id=v3.id,
            test_date=today + timedelta(days=11),
            test_centre="Tripunithura Sub-RTO Track",
            test_category="MCWG",
            status="Scheduled",
        )
    )

    # 9. Released / Available Time Slots (ready for atomic booking demo!)
    db.add_all([
        TimeSlot(
            slot_date=today + timedelta(days=2),
            start_time=time(11, 0),
            end_time=time(12, 0),
            instructor_id=instructors[0].id,
            vehicle_id=v1.id,
            vehicle_category="LMV",
            status="Available",
            is_released_slot=True,
        ),
        TimeSlot(
            slot_date=today + timedelta(days=3),
            start_time=time(16, 0),
            end_time=time(17, 0),
            instructor_id=instructors[1].id,
            vehicle_id=v2.id,
            vehicle_category="LMV",
            status="Available",
            is_released_slot=True,
        ),
        TimeSlot(
            slot_date=today + timedelta(days=4),
            start_time=time(17, 0),
            end_time=time(18, 0),
            instructor_id=instructors[2].id,
            vehicle_id=v3.id,
            vehicle_category="2W-Manual",
            status="Available",
            is_released_slot=False,
        ),
    ])

    # 10. Pending student leave & instructor leave requests for Admin queue
    ananya_future_session = (
        db.query(DrivingSession)
        .filter(DrivingSession.student_id == students[0].id, DrivingSession.status == "Scheduled")
        .order_by(DrivingSession.session_date.desc())
        .first()
    )
    if ananya_future_session:
        db.add(
            StudentLeave(
                student_id=students[0].id,
                session_id=ananya_future_session.id,
                leave_date=ananya_future_session.session_date,
                reason="University laboratory exam scheduled in the morning.",
                status="Pending",
            )
        )
    db.add(
        InstructorLeave(
            instructor_id=instructors[2].id,
            start_date=today + timedelta(days=5),
            end_date=today + timedelta(days=6),
            reason="Attending Kerala MVD instructor refresher seminar.",
            status="Pending",
            affected_student_count=1,
            suggested_replacement_id=instructors[1].id,
        )
    )

    # 11. Accessibility Equipment & Special Care Request
    eq1 = AccessibilityEquipment(
        code="EQ-HAND-CTRL",
        name="Hand-Operated Driving Controls",
        category="Controls",
        description="Push-pull mechanical hand brake and accelerator lever kit.",
        quantity_total=3,
        quantity_available=2,
        additional_fee=2500,
        compatible_vehicle_categories="LMV",
    )
    eq2 = AccessibilityEquipment(
        code="EQ-PEDAL-EXT",
        name="Adjustable Pedal Extensions",
        category="Controls",
        description="Secure bolted brake/accelerator/clutch extension kit.",
        quantity_total=4,
        quantity_available=3,
        additional_fee=1200,
        compatible_vehicle_categories="LMV",
    )
    eq3 = AccessibilityEquipment(
        code="EQ-LUMBAR",
        name="Ergonomic Seat Cushion & Lumbar Support",
        category="Seating",
        description="High-density posture cushion for elevated visibility and back support.",
        quantity_total=6,
        quantity_available=5,
        additional_fee=500,
        compatible_vehicle_categories="LMV",
    )
    eq4 = AccessibilityEquipment(
        code="EQ-SPINNER",
        name="Steering Wheel Spinner Adaptation",
        category="Steering",
        description="Quick-release single-hand steering knob certified for dual-control cars.",
        quantity_total=4,
        quantity_available=3,
        additional_fee=900,
        compatible_vehicle_categories="LMV",
    )
    db.add_all([eq1, eq2, eq3, eq4])
    db.flush()

    db.add(
        AccessibilityRequest(
            student_id=students[3].id,
            request_category="Lumbar Support & Steering Adaptation",
            description="Requesting lumbar cushion and steering knob during automatic LMV lessons.",
            required_equipment=eq4.name,
            equipment_id=eq4.id,
            preferred_schedule="Mid-Morning (10:00-11:00)",
            additional_cost=900,
            status="Under Review",
            assigned_vehicle_id=v2.id,
            assigned_instructor_id=instructors[1].id,
        )
    )

    # 12. Notifications
    db.add_all([
        Notification(
            user_id=students[0].user_id,
            event_type="evaluation_completed",
            title="New Lesson Evaluation Posted",
            message="Suresh Menon posted your latest driving evaluation. Check My Progress for skill feedback.",
            entity_type="evaluation",
        ),
        Notification(
            user_id=students[0].user_id,
            event_type="driving_test_updated",
            title="Driving Test Approaching",
            message="Your LMV driving test at Ernakulam RTO Ground is scheduled in 18 days.",
            entity_type="driving_test",
        ),
        Notification(
            user_id=students[0].user_id,
            event_type="slot_available",
            title="New LMV Slot Released",
            message="An extra LMV training slot opened up 2 days from now (11:00 - 12:00).",
            entity_type="time_slot",
        ),
        Notification(
            user_id=admin_user.id,
            event_type="registration_submitted",
            title="New Registration Pending Review",
            message="Akhil Raj submitted registration FG-202612-0006 for Two-Wheeler Without Gear.",
            entity_type="course_registration",
        ),
        Notification(
            user_id=admin_user.id,
            event_type="vehicle_maintenance_due",
            title="Vehicle Compliance Alert",
            message="KL-07-DC-5571 (Tata Tiago) requires pollution renewal and clutch maintenance.",
            entity_type="vehicle",
        ),
        Notification(
            user_id=instructors[0].user_id,
            event_type="session_scheduled",
            title="Upcoming Lessons Ready",
            message="You have 3 active students assigned (3/5 capacity) with upcoming practical sessions.",
            entity_type="instructor",
        ),
    ])

    for st in students:
        recalculate_student_progress(db, st.id)

    log_audit(
        db,
        action="SYSTEM_SEEDED",
        entity_type="system",
        actor=admin_user,
        new_value={"courses": 5, "vehicles": 5, "instructors": 3, "students": 6},
    )
    db.commit()
    logger.info("FirstGear 360 seed completed successfully.")
