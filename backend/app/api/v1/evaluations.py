from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_current_instructor, require_roles
from app.db.session import get_db
from app.models import (
    DrivingSession,
    Evaluation,
    EvaluationScore,
    Instructor,
    InstructorAssignment,
    Student,
    User,
)
from app.schemas import EvaluationCreate
from app.services.audit_service import log_audit
from app.services.notification_service import create_notification
from app.services.progress_service import SKILL_KEY_TO_LABEL, SKILLS_CATALOG, recalculate_student_progress

router = APIRouter(prefix="/evaluations", tags=["Evaluations"])


@router.get("/skills")
def get_skills_catalog():
    return {"skills": SKILLS_CATALOG}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_evaluation(
    payload: EvaluationCreate,
    instructor: Instructor = Depends(get_current_instructor),
    current_user: User = Depends(require_roles("INSTRUCTOR")),
    db: Session = Depends(get_db),
):
    assignment = (
        db.query(InstructorAssignment)
        .filter(
            InstructorAssignment.instructor_id == instructor.id,
            InstructorAssignment.student_id == payload.student_id,
            InstructorAssignment.is_active.is_(True),
        )
        .first()
    )
    if not assignment:
        raise HTTPException(
            status_code=403,
            detail="Unauthorized: You can only evaluate students assigned to you.",
        )

    student = db.query(Student).filter(Student.id == payload.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    avg_score = round(sum(s.score for s in payload.scores) / len(payload.scores), 2)
    evaluation = Evaluation(
        student_id=student.id,
        instructor_id=instructor.id,
        session_id=payload.session_id,
        lesson_date=payload.lesson_date,
        duration_minutes=payload.duration_minutes,
        skills_practised=payload.skills_practised,
        overall_score=avg_score,
        mistakes_observed=payload.mistakes_observed,
        comments=payload.comments,
        recommended_improvement=payload.recommended_improvement,
        lesson_completion_status=payload.lesson_completion_status,
    )
    db.add(evaluation)
    db.flush()

    seen_keys = set()
    for sc in payload.scores:
        if sc.skill_key in seen_keys:
            continue
        seen_keys.add(sc.skill_key)
        db.add(
            EvaluationScore(
                evaluation_id=evaluation.id,
                skill_key=sc.skill_key,
                skill_label=SKILL_KEY_TO_LABEL.get(sc.skill_key, sc.skill_key.replace("_", " ").title()),
                score=sc.score,
            )
        )

    if payload.session_id and payload.lesson_completion_status == "Completed":
        sess = db.query(DrivingSession).filter(DrivingSession.id == payload.session_id).first()
        if sess and sess.instructor_id == instructor.id:
            sess.status = "Completed"

    db.flush()
    progress = recalculate_student_progress(db, student.id)

    create_notification(
        db,
        user_id=student.user_id,
        event_type="evaluation_completed",
        title="New Lesson Evaluation",
        message=f"Your evaluation for {payload.lesson_date.isoformat()} is ready (Score: {avg_score:.1f}/10).",
        entity_type="evaluation",
        entity_id=evaluation.id,
    )
    log_audit(
        db,
        action="EVALUATION_SUBMITTED",
        entity_type="evaluation",
        entity_id=evaluation.id,
        actor=current_user,
        new_value={"student_id": str(student.id), "overall_score": avg_score},
    )
    db.commit()
    return {
        "id": str(evaluation.id),
        "overall_score": avg_score,
        "student_progress": {
            "overall_average": progress.overall_average,
            "latest_score": progress.latest_score,
            "test_readiness": progress.test_readiness,
            "weak_areas": progress.weak_areas,
        },
    }


@router.get("/instructor/me")
def list_my_evaluations(
    instructor: Instructor = Depends(get_current_instructor),
    db: Session = Depends(get_db),
):
    evals = (
        db.query(Evaluation)
        .options(
            joinedload(Evaluation.scores),
            joinedload(Evaluation.student).joinedload(Student.user),
        )
        .filter(Evaluation.instructor_id == instructor.id)
        .order_by(Evaluation.lesson_date.desc(), Evaluation.created_at.desc())
        .all()
    )
    return {
        "items": [
            {
                "id": str(e.id),
                "student_id": str(e.student_id),
                "student_name": e.student.user.full_name if e.student and e.student.user else None,
                "lesson_date": e.lesson_date.isoformat(),
                "duration_minutes": e.duration_minutes,
                "overall_score": round(e.overall_score, 1),
                "mistakes_observed": e.mistakes_observed,
                "comments": e.comments,
                "recommended_improvement": e.recommended_improvement,
                "lesson_completion_status": e.lesson_completion_status,
                "scores": [
                    {"skill_key": sc.skill_key, "skill_label": sc.skill_label, "score": sc.score}
                    for sc in e.scores
                ],
            }
            for e in evals
        ],
        "total": len(evals),
    }
