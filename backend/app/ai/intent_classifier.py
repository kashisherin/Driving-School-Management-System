from __future__ import annotations


def classify_intent(message: str) -> str:
    text = message.lower().strip()
    if any(k in text for k in ["fee", "cost", "price", "charge", "ഫീസ്", "शुल्क", "फीस"]):
        return "check_fees"
    if any(k in text for k in ["support", "human", "call", "help desk", "contact", "സഹായം"]):
        return "talk_to_support"
    if any(k in text for k in ["ask about registration", "document", "how to register", "eligibility"]):
        return "registration_info"
    if any(k in text for k in ["apply", "register", "enrol", "enroll", "licence", "license", "അപേക്ഷ", "लाइसेंस"]):
        return "apply_licence"
    if any(k in text for k in ["course", "view available", "available courses", "കോഴ്സ്", "कोर्स"]):
        return "view_courses"
    if any(k in text for k in ["slot", "schedule", "time", "class"]):
        return "schedule_query"
    if any(k in text for k in ["progress", "score", "evaluation", "improve", "weak"]):
        return "progress_query"
    return "general"
