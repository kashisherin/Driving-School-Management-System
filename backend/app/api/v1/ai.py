from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.ai.conversation_manager import (
    append_message,
    get_or_create_conversation,
    get_recent_messages,
)
from app.ai.ollama_client import ollama_client
from app.ai.registration_agent import WELCOME_MESSAGES, WELCOME_OPTIONS, handle_registration_turn
from app.ai.scheduling_assistant import explain_schedule_options
from app.core.deps import get_current_user
from app.core.rate_limit import ai_rate_limiter
from app.db.session import get_db
from app.models import AIConversation, AIMessage, Student, User
from app.schemas import AIChatRequest

router = APIRouter(prefix="/ai", tags=["AI Assistant"])


@router.get("/health")
async def ai_health():
    return await ollama_client.check_health()


@router.get("/conversations")
def list_my_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    convs = (
        db.query(AIConversation)
        .filter(AIConversation.user_id == current_user.id)
        .order_by(AIConversation.updated_at.desc())
        .limit(15)
        .all()
    )
    return {
        "items": [
            {
                "id": str(c.id),
                "agent_type": c.agent_type,
                "language": c.language,
                "status": c.status,
                "current_step": c.current_step,
                "updated_at": c.updated_at.isoformat(),
            }
            for c in convs
        ]
    }


@router.get("/conversations/{conversation_id}/messages")
def get_conversation_messages(
    conversation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(AIConversation)
        .filter(AIConversation.id == conversation_id, AIConversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    msgs = (
        db.query(AIMessage)
        .filter(AIMessage.conversation_id == conv.id)
        .order_by(AIMessage.created_at.asc())
        .all()
    )
    return {
        "conversation_id": str(conv.id),
        "current_step": conv.current_step,
        "language": conv.language,
        "messages": [
            {
                "id": str(m.id),
                "role": m.role,
                "content": m.content,
                "provider": m.provider,
                "metadata": json.loads(m.metadata_json) if m.metadata_json else None,
                "created_at": m.created_at.isoformat(),
            }
            for m in msgs
        ],
    }


@router.post("/chat")
async def ai_chat(
    payload: AIChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ai_rate_limiter.check(f"ai:{current_user.id}")

    conv = get_or_create_conversation(
        db,
        user=current_user,
        conversation_id=payload.conversation_id,
        agent_type=payload.agent_type,
        language=payload.language,
    )

    # Seed welcome message on brand new conversations
    existing_count = db.query(AIMessage).filter(AIMessage.conversation_id == conv.id).count()
    if existing_count == 0:
        append_message(
            db,
            conv=conv,
            role="assistant",
            content=WELCOME_MESSAGES.get(conv.language, WELCOME_MESSAGES["en"]),
            metadata={"suggested_replies": WELCOME_OPTIONS},
            provider="system",
        )

    append_message(db, conv=conv, role="user", content=payload.message.strip(), provider="user")
    recent = get_recent_messages(db, conv.id, limit=12)

    if payload.agent_type == "scheduling":
        student = db.query(Student).filter(Student.user_id == current_user.id).first()
        if not student:
            raise HTTPException(status_code=403, detail="Scheduling assistant requires a student profile")
        sched = await explain_schedule_options(db, student_id=student.id, language=conv.language)
        result = {
            "reply": sched["summary"],
            "suggested_replies": ["Check available slots", "Apply for a driving licence"],
            "current_step": conv.current_step,
            "progress_percent": 100,
            "cards": sched.get("available_slots", []),
            "provider": sched["provider"],
            "registration": None,
        }
    else:
        result = await handle_registration_turn(
            db,
            user=current_user,
            conv=conv,
            user_message=payload.message.strip(),
            language=conv.language,
            recent_messages=recent,
        )

    assistant_msg = append_message(
        db,
        conv=conv,
        role="assistant",
        content=result["reply"],
        metadata={
            "suggested_replies": result["suggested_replies"],
            "cards": result["cards"],
            "registration": result["registration"],
            "progress_percent": result["progress_percent"],
        },
        provider=result["provider"],
    )
    db.commit()

    return {
        "conversation_id": str(conv.id),
        "message_id": str(assistant_msg.id),
        "created_at": assistant_msg.created_at.isoformat(),
        **result,
    }
