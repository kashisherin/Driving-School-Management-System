from __future__ import annotations

import json
import re
import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.ai.conversation_manager import load_context, save_context
from app.ai.intent_classifier import classify_intent
from app.ai.ollama_client import ollama_client
from app.ai.prompts import REGISTRATION_SYSTEM_PROMPT
from app.ai.tools import tool_create_registration, tool_list_courses
from app.models import AIConversation, User

WELCOME_OPTIONS = [
    "Apply for a driving licence",
    "View available courses",
    "Check course fees",
    "Ask about registration",
    "Talk to support",
]

WELCOME_MESSAGES = {
    "en": "Hey! Welcome to FirstGear Driving School. How can I help you today?",
    "ml": "ഹായ്! ഫസ്റ്റ്ഗിയർ ഡ്രൈവിംഗ് സ്കൂളിലേക്ക് സ്വാഗതം. ഇന്ന് എനിക്ക് എങ്ങനെ സഹായിക്കാനാകും?",
    "hi": "नमस्ते! फर्स्टगियर ड्राइविंग स्कूल में आपका स्वागत है। आज मैं आपकी कैसे मदद कर सकता हूँ?",
}

STEP_PROGRESS = {
    "welcome": 10,
    "select_category": 25,
    "select_course": 40,
    "collect_name": 52,
    "collect_phone": 64,
    "collect_dob": 74,
    "collect_address": 82,
    "collect_schedule": 88,
    "documents_info": 92,
    "confirm_summary": 96,
    "submitted": 100,
}

CATEGORY_OPTIONS = [
    "Two-wheeler without gear",
    "Two-wheeler with gear",
    "Light Motor Vehicle",
    "Transport / Heavy Vehicle",
    "Multiple categories",
]


def _extract_phone(text: str) -> Optional[str]:
    match = re.search(r"(\+?\d[\d\s\-]{7,15}\d)", text)
    return re.sub(r"[\s\-]", "", match.group(1)) if match else None


def _extract_dob(text: str) -> Optional[str]:
    for pattern in (r"\b(\d{4}-\d{2}-\d{2})\b", r"\b(\d{2}[/-]\d{2}[/-]\d{4})\b"):
        m = re.search(pattern, text)
        if m:
            return m.group(1)
    return None


def _match_course(courses: List[Dict[str, Any]], text: str) -> Optional[Dict[str, Any]]:
    t = text.lower().strip()
    for c in courses:
        if c["code"].lower() in t or c["name"].lower() in t or c["id"].lower() == t:
            return c
    if "without gear" in t or "scooter" in t or "mcwog" in t:
        return next((c for c in courses if "mcwog" in c["code"].lower() or "without" in c["name"].lower()), None)
    if "with gear" in t or "motorcycle" in t or "mcwg" in t:
        return next((c for c in courses if "mcwg" in c["code"].lower() or "with gear" in c["name"].lower()), None)
    if "lmv" in t or "light motor" in t or "car" in t:
        return next((c for c in courses if "lmv" in c["code"].lower() or "light motor" in c["licence_category"].lower()), None)
    if "transport" in t or "heavy" in t or "hmv" in t or "bus" in t or "truck" in t:
        return next((c for c in courses if "hmv" in c["code"].lower() or "transport" in c["licence_category"].lower()), None)
    if "multiple" in t or "combo" in t:
        return next((c for c in courses if "combo" in c["code"].lower() or "multiple" in c["licence_category"].lower()), None)
    return None


async def handle_registration_turn(
    db: Session,
    *,
    user: User,
    conv: AIConversation,
    user_message: str,
    language: str,
    recent_messages: List[Dict[str, str]],
) -> Dict[str, Any]:
    ctx = load_context(conv)
    courses = tool_list_courses(db)
    step = conv.current_step or "welcome"
    intent = classify_intent(user_message)
    msg_lower = user_message.lower().strip()
    provider = "guided_verified"
    cards: List[Dict[str, Any]] = []
    suggested: List[str] = []
    reply = ""
    registration_created: Optional[Dict[str, Any]] = None

    # Allow restarting at any time
    if msg_lower in ("restart", "start over", "reset"):
        conv.current_step = "welcome"
        save_context(conv, {})
        return {
            "reply": WELCOME_MESSAGES.get(language, WELCOME_MESSAGES["en"]),
            "suggested_replies": WELCOME_OPTIONS,
            "current_step": "welcome",
            "progress_percent": STEP_PROGRESS["welcome"],
            "cards": [],
            "provider": provider,
            "registration": None,
        }

    # Global quick intents when not mid-data-entry confirmation
    if step in ("welcome", "submitted") or intent in ("view_courses", "check_fees", "talk_to_support", "registration_info"):
        if intent == "view_courses":
            cards = courses
            reply = (
                "Here are the live courses currently offered by FirstGear Driving School "
                "(fetched directly from our course catalogue):"
            )
            suggested = ["Apply for a driving licence", "Check course fees"] + [c["name"] for c in courses[:2]]
            conv.current_step = "select_course"
            save_context(conv, ctx)
            return {
                "reply": reply,
                "suggested_replies": suggested,
                "current_step": conv.current_step,
                "progress_percent": STEP_PROGRESS[conv.current_step],
                "cards": cards,
                "provider": provider,
                "registration": None,
            }
        if intent == "check_fees":
            lines = [
                f"• {c['name']} ({c['licence_category']}): INR {c['total_fee']:,.0f} "
                f"({c['total_sessions']} sessions / {c['duration_days']} days"
                + (f", includes {c['additional_charges_note']}" if c["additional_charges_note"] else "")
                + ")"
                for c in courses
            ]
            reply = (
                "Here are the current verified course fees from our administrator catalogue:\n\n"
                + ("\n".join(lines) if lines else "No active courses are currently published.")
                + "\n\nWould you like to apply for one of these courses?"
            )
            cards = courses
            suggested = ["Apply for a driving licence", "Ask about registration", "Talk to support"]
            save_context(conv, ctx)
            return {
                "reply": reply,
                "suggested_replies": suggested,
                "current_step": step,
                "progress_percent": STEP_PROGRESS.get(step, 15),
                "cards": cards,
                "provider": provider,
                "registration": None,
            }
        if intent == "registration_info":
            reply = (
                "To register at FirstGear 360, I'll guide you through:\n"
                "1. Choosing your licence category & verified course.\n"
                "2. Sharing your full name, phone number, date of birth, address, and preferred schedule.\n"
                "3. Uploading supporting documents (ID proof, address proof, and passport-size photo) securely.\n"
                "4. Reviewing the summary and explicitly confirming submission.\n\n"
                "Note: Final approval, instructor assignment, vehicle allocation, and test dates are handled by the administrator after verification."
            )
            suggested = ["Apply for a driving licence", "View available courses", "Check course fees"]
            save_context(conv, ctx)
            return {
                "reply": reply,
                "suggested_replies": suggested,
                "current_step": step,
                "progress_percent": STEP_PROGRESS.get(step, 15),
                "cards": [],
                "provider": provider,
                "registration": None,
            }
        if intent == "talk_to_support":
            reply = (
                "I've noted that you'd like to speak with our support team. "
                "You can also visit Help & Support from the sidebar for office hours, phone contact, and accessible driving queries. "
                "Would you like to continue registering in the meantime?"
            )
            suggested = ["Apply for a driving licence", "View available courses"]
            save_context(conv, ctx)
            return {
                "reply": reply,
                "suggested_replies": suggested,
                "current_step": step,
                "progress_percent": STEP_PROGRESS.get(step, 15),
                "cards": [],
                "provider": provider,
                "registration": None,
            }

    # Try enriching natural-language extraction with Ollama when available
    ollama_extracted: Dict[str, Any] = {}
    if step not in ("confirm_summary",):
        llm_resp = await ollama_client.chat_json(
            system_prompt=REGISTRATION_SYSTEM_PROMPT.format(
                language=language,
                context_data=json.dumps({"step": step, "collected": ctx, "courses": courses}, default=str),
            ),
            messages=recent_messages,
        )
        if llm_resp and isinstance(llm_resp.get("extracted"), dict):
            ollama_extracted = {k: v for k, v in llm_resp["extracted"].items() if v}
            provider = f"ollama:{llm_resp.get('_model', 'local')}"

    # Step state machine backed by real DB courses & registration API
    if step == "welcome" or intent == "apply_licence":
        conv.current_step = "select_category"
        reply = (
            "Great! Let's get you registered with FirstGear Driving School.\n"
            "Which driving licence category would you like to apply for?"
        )
        suggested = CATEGORY_OPTIONS
        save_context(conv, ctx)
    elif step == "select_category":
        matched_courses = tool_list_courses(db, user_message)
        if not matched_courses:
            matched_courses = courses
        matched_single = _match_course(courses, user_message)
        if len(matched_courses) == 1 or (matched_single and ("code" in msg_lower or matched_single["name"].lower() == msg_lower)):
            selected = matched_single or matched_courses[0]
            ctx["selected_course"] = selected
            conv.current_step = "collect_name"
            reply = (
                f"You selected **{selected['name']}** ({selected['licence_category']}).\n"
                f"• Duration: {selected['duration_days']} days ({selected['total_sessions']} sessions)\n"
                f"• Verified Fee: INR {selected['total_fee']:,.0f} (Base INR {selected['base_fee']:,.0f} + Additional INR {selected['additional_charges']:,.0f})\n"
                f"• Schedules: {selected.get('available_schedules') or 'Morning / Evening batches'}\n\n"
                f"Let's collect your details. What is your **full name**? (Or reply with your existing name: {user.full_name})"
            )
            suggested = [user.full_name]
        else:
            cards = matched_courses
            conv.current_step = "select_course"
            reply = "Here are the matching verified courses from our database. Please select your preferred course:"
            suggested = [c["name"] for c in matched_courses[:5]]
        save_context(conv, ctx)
    elif step == "select_course":
        selected = _match_course(courses, user_message) or (
            next((c for c in courses if c["code"] == ollama_extracted.get("course_code")), None)
        )
        if not selected:
            cards = courses
            reply = "I couldn't match that to an active course in our database. Please pick one of the courses below:"
            suggested = [c["name"] for c in courses[:5]]
        else:
            ctx["selected_course"] = selected
            conv.current_step = "collect_name"
            reply = (
                f"Excellent choice — **{selected['name']}**.\n"
                f"• Total Fee: INR {selected['total_fee']:,.0f}\n"
                f"• Sessions: {selected['total_sessions']} practical sessions ({selected['session_duration_minutes']} min each)\n"
                f"• Eligibility: {selected.get('eligibility_info') or 'Subject to RTO verification'}\n\n"
                "Please confirm your **full name** for the registration record:"
            )
            suggested = [user.full_name]
        save_context(conv, ctx)
    elif step == "collect_name":
        name = (ollama_extracted.get("full_name") or user_message).strip()
        if len(name) < 2:
            reply = "Please enter your valid full name (at least 2 characters)."
            suggested = [user.full_name]
        else:
            ctx["full_name"] = name
            conv.current_step = "collect_phone"
            reply = f"Thanks, {name}. What is your **phone number**?"
            suggested = [user.phone] if user.phone else []
        save_context(conv, ctx)
    elif step == "collect_phone":
        phone = _extract_phone(ollama_extracted.get("phone") or user_message)
        if not phone:
            reply = "Please provide a valid phone number (e.g., +919876543210 or 9876543210)."
            suggested = [user.phone] if user.phone else []
        else:
            ctx["phone"] = phone
            conv.current_step = "collect_dob"
            reply = "Got it. What is your **date of birth** (YYYY-MM-DD or DD/MM/YYYY)?"
        save_context(conv, ctx)
    elif step == "collect_dob":
        dob = _extract_dob(ollama_extracted.get("date_of_birth") or user_message)
        if not dob:
            reply = "Please enter your date of birth in YYYY-MM-DD or DD/MM/YYYY format."
        else:
            ctx["date_of_birth"] = dob
            conv.current_step = "collect_address"
            reply = "Thank you. Please enter your **residential address**."
        save_context(conv, ctx)
    elif step == "collect_address":
        address = (ollama_extracted.get("address") or user_message).strip()
        if len(address) < 5:
            reply = "Please share a complete address so we can process your registration documents."
        else:
            ctx["address"] = address
            conv.current_step = "collect_schedule"
            selected = ctx.get("selected_course") or {}
            sched_str = selected.get("available_schedules") or "Morning (07:00-09:00), Afternoon (14:00-16:00), Evening (17:00-19:00)"
            suggested = [s.strip() for s in sched_str.split(",") if s.strip()][:4]
            reply = "Which **preferred training schedule** works best for you?"
        save_context(conv, ctx)
    elif step == "collect_schedule":
        ctx["preferred_schedule"] = user_message.strip()
        ctx["preferred_language"] = language
        conv.current_step = "documents_info"
        reply = (
            "Great! Before we submit, please note the required documents:\n"
            "• Identity proof (e.g. Aadhaar / Passport / Voter ID)\n"
            "• Address proof\n"
            "• Passport-size photograph\n\n"
            "You can upload these securely using the **Attach Document** button below now or right after submission. "
            "Ready to review your complete registration summary?"
        )
        suggested = ["Review Summary", "I'll upload documents after submitting"]
        save_context(conv, ctx)
    elif step == "documents_info":
        selected = ctx.get("selected_course") or {}
        conv.current_step = "confirm_summary"
        reply = (
            "Please review your **Registration Summary**:\n\n"
            f"• **Course**: {selected.get('name', 'Pending')} ({selected.get('licence_category', '')})\n"
            f"• **Verified Fee**: INR {selected.get('total_fee', 0):,.0f}\n"
            f"• **Full Name**: {ctx.get('full_name')}\n"
            f"• **Phone**: {ctx.get('phone')}\n"
            f"• **Date of Birth**: {ctx.get('date_of_birth')}\n"
            f"• **Address**: {ctx.get('address')}\n"
            f"• **Preferred Language**: {ctx.get('preferred_language', language).upper()}\n"
            f"• **Preferred Schedule**: {ctx.get('preferred_schedule')}\n\n"
            "Do you confirm submitting this registration for administrator verification?"
        )
        suggested = ["Confirm & Submit Registration", "Restart"]
        save_context(conv, ctx)
    elif step == "confirm_summary":
        if any(w in msg_lower for w in ("confirm", "submit", "yes", "ok", "proceed", "അതെ", "हाँ")):
            selected = ctx.get("selected_course")
            if not selected or not selected.get("id"):
                conv.current_step = "select_course"
                reply = "Please select a course before submitting."
                cards = courses
                suggested = [c["name"] for c in courses[:4]]
            else:
                reg = tool_create_registration(
                    db,
                    user=user,
                    course_id=uuid.UUID(selected["id"]),
                    full_name=ctx.get("full_name", user.full_name),
                    phone=ctx.get("phone", user.phone or ""),
                    date_of_birth=ctx.get("date_of_birth"),
                    address=ctx.get("address"),
                    preferred_language=ctx.get("preferred_language", language),
                    preferred_schedule=ctx.get("preferred_schedule"),
                    conversation_id=conv.id,
                )
                conv.current_step = "submitted"
                conv.status = "Completed"
                save_context(conv, {**ctx, "registration_number": reg.registration_number})
                registration_created = {
                    "id": str(reg.id),
                    "registration_number": reg.registration_number,
                    "status": reg.status,
                    "total_fee": float(reg.total_fee),
                    "course_name": selected.get("name"),
                }
                reply = (
                    f"Your registration has been submitted successfully!\n\n"
                    f"• **Registration ID**: `{reg.registration_number}`\n"
                    f"• **Status**: Submitted (pending administrator verification)\n"
                    f"• **Course Fee Invoice**: INR {float(reg.total_fee):,.0f}\n\n"
                    "Our administrator has been notified. Once approved, your instructor, vehicle, "
                    "and training timetable will appear automatically on your dashboard."
                )
                suggested = ["View available courses", "Ask about registration", "Restart"]
        else:
            reply = "No problem — I haven't submitted anything yet. Say **Confirm & Submit Registration** when ready, or **Restart** to change your details."
            suggested = ["Confirm & Submit Registration", "Restart"]
    else:
        reply = WELCOME_MESSAGES.get(language, WELCOME_MESSAGES["en"])
        suggested = WELCOME_OPTIONS
        conv.current_step = "welcome"

    return {
        "reply": reply,
        "suggested_replies": suggested,
        "current_step": conv.current_step,
        "progress_percent": STEP_PROGRESS.get(conv.current_step, 10),
        "cards": cards,
        "provider": provider,
        "registration": registration_created,
    }
