from __future__ import annotations

import json
import uuid
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.ai.ollama_client import ollama_client
from app.ai.prompts import SCHEDULING_SYSTEM_PROMPT
from app.ai.tools import tool_get_available_slots, tool_get_student_upcoming_sessions


async def explain_schedule_options(
    db: Session,
    *,
    student_id: uuid.UUID,
    language: str = "en",
) -> Dict[str, Any]:
    upcoming = tool_get_student_upcoming_sessions(db, student_id)
    available = tool_get_available_slots(db)
    data = {"upcoming_sessions": upcoming, "available_slots": available}

    llm = await ollama_client.chat_json(
        system_prompt=SCHEDULING_SYSTEM_PROMPT.format(
            language=language, schedule_data=json.dumps(data, default=str)
        ),
        messages=[{"role": "user", "content": "Summarize my upcoming sessions and open slots."}],
    )
    if llm and llm.get("reply"):
        return {"summary": llm["reply"], "provider": f"ollama:{llm.get('_model', 'local')}", **data}

    if not upcoming and not available:
        summary = "You currently have no upcoming sessions scheduled and no open released slots."
    else:
        parts = []
        if upcoming:
            nxt = upcoming[0]
            parts.append(
                f"Your next scheduled lesson is on {nxt['date']} from {nxt['start_time']} to {nxt['end_time']}."
            )
        if available:
            parts.append(
                f"There are currently {len(available)} open released slot(s) available for instant first-come booking."
            )
        else:
            parts.append("There are no extra released slots open right now.")
        summary = " ".join(parts)

    return {"summary": summary, "provider": "verified_rule_engine", **data}
