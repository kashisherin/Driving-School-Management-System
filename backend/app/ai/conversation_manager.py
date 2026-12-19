from __future__ import annotations

import json
import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models import AIConversation, AIMessage, User


def get_or_create_conversation(
    db: Session,
    *,
    user: User,
    conversation_id: Optional[uuid.UUID] = None,
    agent_type: str = "registration",
    language: str = "en",
) -> AIConversation:
    if conversation_id:
        conv = (
            db.query(AIConversation)
            .filter(AIConversation.id == conversation_id, AIConversation.user_id == user.id)
            .first()
        )
        if conv:
            if language and conv.language != language:
                conv.language = language
            return conv

    conv = AIConversation(
        user_id=user.id,
        agent_type=agent_type,
        language=language or user.preferred_language or "en",
        status="Active",
        current_step="welcome",
        context_json=json.dumps({}),
    )
    db.add(conv)
    db.flush()
    return conv


def load_context(conv: AIConversation) -> Dict[str, Any]:
    try:
        data = json.loads(conv.context_json or "{}")
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def save_context(conv: AIConversation, context: Dict[str, Any]) -> None:
    conv.context_json = json.dumps(context, default=str, ensure_ascii=False)


def append_message(
    db: Session,
    *,
    conv: AIConversation,
    role: str,
    content: str,
    metadata: Optional[Dict[str, Any]] = None,
    provider: str = "system",
) -> AIMessage:
    msg = AIMessage(
        conversation_id=conv.id,
        role=role,
        content=content,
        metadata_json=json.dumps(metadata, default=str, ensure_ascii=False) if metadata else None,
        provider=provider,
    )
    db.add(msg)
    db.flush()
    return msg


def get_recent_messages(db: Session, conversation_id: uuid.UUID, limit: int = 12) -> List[Dict[str, str]]:
    rows = (
        db.query(AIMessage)
        .filter(AIMessage.conversation_id == conversation_id)
        .order_by(AIMessage.created_at.desc())
        .limit(limit)
        .all()
    )
    rows.reverse()
    return [{"role": r.role, "content": r.content} for r in rows]
