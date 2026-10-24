"""
Clinical triage classification engine.
"""
from typing import Tuple


def run_triage(text: str) -> Tuple[str, str, str]:
    """
    Runs clinical triage on patient complaint text.
    Returns: (care_type, urgency, reason)
    """
    if not text:
        return ("nurse", "routine", "No symptoms specified")

    text_lower = text.lower()
    if any(k in text_lower for k in ["emergency", "severe", "acute", "critical"]):
        return ("paramedic", "immediate", "Severe acute symptoms detected")
    elif any(k in text_lower for k in ["doctor", "specialist", "cardio", "neuro"]):
        return ("specialist", "same_day", "Specialist consultation recommended")
    elif any(k in text_lower for k in ["consult", "fever", "cough", "cold", "gp"]):
        return ("gp_teleconsult", "same_day", "General practitioner consultation")
    else:
        return ("nurse", "same_day", "Home nursing care indicated")
