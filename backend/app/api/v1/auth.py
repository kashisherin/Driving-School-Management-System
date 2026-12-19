from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from jose import JWTError
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.deps import get_current_user
from app.core.rate_limit import auth_rate_limiter
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
    hash_password,
    verify_password,
)
from app.db.session import get_db
from app.models import Role, Student, StudentProgress, User
from app.schemas import LoginRequest, RefreshRequest, RegisterStudentAccountRequest, TokenResponse
from app.services.audit_service import log_audit

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _serialize_user(user: User, db: Session) -> dict:
    role_name = user.role.name if user.role else ""
    data = {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "phone": user.phone,
        "role": role_name,
        "preferred_language": user.preferred_language,
        "avatar_url": user.avatar_url,
        "is_active": user.is_active,
    }
    if role_name == "STUDENT":
        student = db.query(Student).filter(Student.user_id == user.id).first()
        if student:
            data["student_id"] = str(student.id)
            data["registration_code"] = student.registration_code
            data["registration_status"] = student.registration_status
    elif role_name == "INSTRUCTOR":
        from app.models import Instructor
        inst = db.query(Instructor).filter(Instructor.user_id == user.id).first()
        if inst:
            data["instructor_id"] = str(inst.id)
            data["instructor_code"] = inst.instructor_code
    return data


def _set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    is_prod = settings.ENVIRONMENT.lower() == "production"
    response.set_cookie(
        key="fg_access_token",
        value=access_token,
        httponly=True,
        samesite="lax",
        secure=is_prod,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    response.set_cookie(
        key="fg_refresh_token",
        value=refresh_token,
        httponly=True,
        samesite="lax",
        secure=is_prod,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    client_ip = request.client.host if request.client else "unknown"
    auth_rate_limiter.check(f"login:{client_ip}")

    user = (
        db.query(User)
        .options(joinedload(User.role))
        .filter(User.email == payload.email.lower().strip(), User.deleted_at.is_(None))
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated. Please contact administration.",
        )

    role_name = user.role.name if user.role else "STUDENT"
    access_token = create_access_token(str(user.id), role_name)
    refresh_token = create_refresh_token(str(user.id), role_name)
    user.last_login_at = datetime.now(timezone.utc)
    log_audit(
        db,
        action="USER_LOGIN",
        entity_type="user",
        entity_id=user.id,
        actor=user,
        ip_address=client_ip,
    )
    db.commit()

    _set_auth_cookies(response, access_token, refresh_token)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=_serialize_user(user, db),
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_student(
    payload: RegisterStudentAccountRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else "unknown"
    auth_rate_limiter.check(f"register:{client_ip}")

    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    student_role = db.query(Role).filter(Role.name == "STUDENT").first()
    if not student_role:
        raise HTTPException(status_code=500, detail="System roles not initialized")

    user = User(
        email=email,
        phone=payload.phone.strip(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role_id=student_role.id,
        preferred_language=payload.preferred_language or "en",
        is_active=True,
    )
    db.add(user)
    db.flush()

    reg_code = f"FG-NEW-{uuid.uuid4().hex[:6].upper()}"
    student = Student(
        user_id=user.id,
        registration_code=reg_code,
        registration_status="Draft",
    )
    db.add(student)
    db.flush()
    db.add(StudentProgress(student_id=student.id))
    log_audit(
        db,
        action="STUDENT_SIGNUP",
        entity_type="student",
        entity_id=student.id,
        actor=user,
        new_value={"email": email, "registration_code": reg_code},
        ip_address=client_ip,
    )
    db.commit()

    user = db.query(User).options(joinedload(User.role)).filter(User.id == user.id).first()
    access_token = create_access_token(str(user.id), "STUDENT")
    refresh_token = create_refresh_token(str(user.id), "STUDENT")
    _set_auth_cookies(response, access_token, refresh_token)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=_serialize_user(user, db),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(
    payload: RefreshRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    token = payload.refresh_token or request.cookies.get("fg_refresh_token")
    if not token:
        raise HTTPException(status_code=401, detail="Refresh token missing")
    try:
        decoded = decode_refresh_token(token)
        user_id = uuid.UUID(str(decoded.get("sub")))
    except (JWTError, ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

    user = (
        db.query(User)
        .options(joinedload(User.role))
        .filter(User.id == user_id, User.is_active.is_(True), User.deleted_at.is_(None))
        .first()
    )
    if not user:
        raise HTTPException(status_code=401, detail="User not found or inactive")

    role_name = user.role.name if user.role else "STUDENT"
    new_access = create_access_token(str(user.id), role_name)
    new_refresh = create_refresh_token(str(user.id), role_name)
    _set_auth_cookies(response, new_access, new_refresh)
    return TokenResponse(
        access_token=new_access,
        refresh_token=new_refresh,
        user=_serialize_user(user, db),
    )


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie("fg_access_token")
    response.delete_cookie("fg_refresh_token")
    return {"message": "Signed out successfully"}


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _serialize_user(current_user, db)
