from __future__ import annotations

import json
import uuid
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.db.base import utcnow
from app.models import AuditLog, User


def _serialize(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    return json.dumps(value, default=str, ensure_ascii=False)


def log_audit(
    db: Session,
    *,
    action: str,
    entity_type: str,
    entity_id: Optional[str | uuid.UUID] = None,
    actor: Optional[User] = None,
    previous_value: Any = None,
    new_value: Any = None,
    ip_address: Optional[str] = None,
) -> AuditLog:
    entry = AuditLog(
        actor_id=actor.id if actor else None,
        actor_name=actor.full_name if actor else "System",
        actor_role=(actor.role.name if actor and actor.role else "SYSTEM"),
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        previous_value=_serialize(previous_value),
        new_value=_serialize(new_value),
        ip_address=ip_address,
        created_at=utcnow(),
    )
    db.add(entry)
    return entry
