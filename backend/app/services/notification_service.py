from __future__ import annotations

import uuid
from typing import Iterable, Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Notification, Role, User


def create_notification(
    db: Session,
    *,
    user_id: uuid.UUID,
    event_type: str,
    title: str,
    message: str,
    entity_type: Optional[str] = None,
    entity_id: Optional[str | uuid.UUID] = None,
    channel: str = "in_app",
) -> Notification:
    notification = Notification(
        user_id=user_id,
        event_type=event_type,
        title=title,
        message=message,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id else None,
        channel=channel,
    )
    db.add(notification)
    return notification


def notify_users(
    db: Session,
    *,
    user_ids: Iterable[uuid.UUID],
    event_type: str,
    title: str,
    message: str,
    entity_type: Optional[str] = None,
    entity_id: Optional[str | uuid.UUID] = None,
) -> int:
    count = 0
    seen: set[uuid.UUID] = set()
    for uid in user_ids:
        if uid in seen:
            continue
        seen.add(uid)
        create_notification(
            db,
            user_id=uid,
            event_type=event_type,
            title=title,
            message=message,
            entity_type=entity_type,
            entity_id=entity_id,
        )
        count += 1
    return count


def notify_admins(
    db: Session,
    *,
    event_type: str,
    title: str,
    message: str,
    entity_type: Optional[str] = None,
    entity_id: Optional[str | uuid.UUID] = None,
) -> int:
    admin_role = db.query(Role).filter(Role.name == "ADMIN").first()
    if not admin_role:
        return 0
    admin_ids = [
        row[0]
        for row in db.query(User.id)
        .filter(User.role_id == admin_role.id, User.is_active.is_(True), User.deleted_at.is_(None))
        .all()
    ]
    return notify_users(
        db,
        user_ids=admin_ids,
        event_type=event_type,
        title=title,
        message=message,
        entity_type=entity_type,
        entity_id=entity_id,
    )


def get_notification_channels_status() -> dict:
    return {
        "in_app": {"configured": True, "status": "Active"},
        "email": {
            "configured": bool(settings.SMTP_HOST),
            "status": "Active" if settings.SMTP_HOST else "Not configured (set SMTP_HOST)",
        },
        "whatsapp": {
            "configured": bool(settings.WHATSAPP_API_TOKEN),
            "status": "Active" if settings.WHATSAPP_API_TOKEN else "Not configured (set WHATSAPP_API_TOKEN)",
        },
        "sms": {"configured": False, "status": "Not configured"},
    }
