from __future__ import annotations

import json
import uuid
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.ai.ollama_client import ollama_client
from app.ai.prompts import PROGRESS_SYSTEM_PROMPT
from app.ai.tools import tool_get_student_evaluation_summary


async def generate_progress_recommendation(
    db: Session,
    *,
    student_id: uuid.UUID,
    language: str = "en",
) -> Dict[str, Any]:
    summary = tool_get_student_evaluation_summary(db, student_id)
    if summary["total_evaluations"] == 0:
        return {
            "recommendation": (
                "No instructor evaluations have been recorded yet. Once your instructor completes "
                "your first lesson evaluation, personalized recommendations based on your actual "
                "scores will appear here."
            ),
            "provider": "verified_rule_engine",
            "basis": summary,
        }

    llm = await ollama_client.chat_json(
        system_prompt=PROGRESS_SYSTEM_PROMPT.format(
            language=language, evaluation_data=json.dumps(summary, default=str)
        ),
        messages=[
            {
                "role": "user",
                "content": (
                    "Return JSON with key 'recommendation' containing a short encouraging insight "
                    "grounded strictly in the verified evaluation records."
                ),
            }
        ],
    )
    if llm and llm.get("recommendation"):
        return {
            "recommendation": llm["recommendation"],
            "provider": f"ollama:{llm.get('_model', 'local')}",
            "basis": summary,
        }

    strong = summary["strongest_skills"][0] if summary["strongest_skills"] else None
    weak = summary["weakest_skills"][0] if summary["weakest_skills"] else None
    parts = []
    if strong:
        parts.append(f"Your strongest area is {strong['skill']} ({strong['score']}/10).")
    if weak and weak["score"] < 7.5:
        parts.append(
            f"{weak['skill']} ({weak['score']}/10) requires additional focused practice in your upcoming sessions."
        )
    if summary["recent_recommendations"]:
        parts.append(f"Latest instructor note: {summary['recent_recommendations'][0]}")
    parts.append(
        f"Current overall average: {summary['overall_average']}/10 ({summary['test_readiness']}). "
        "Official assessments are determined by your assigned instructor."
    )
    return {
        "recommendation": " ".join(parts),
        "provider": "verified_rule_engine",
        "basis": summary,
    }
