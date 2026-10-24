"""
Emergency red flag detection engine.
"""


def check_emergency_red_flag(transcript: str) -> bool:
    """
    Checks patient transcript for clinical emergency red flags (Call 108 pathway).
    """
    if not transcript:
        return False
    transcript_lower = transcript.lower()
    red_flags = [
        "chest pain",
        "chest_pain",
        "heart attack",
        "difficulty breathing",
        "difficulty_breathing",
        "breathless",
        "unresponsive",
        "behosh",
        "severe bleeding",
        "bleeding",
        "choking",
        "stroke",
        "seizure",
    ]
    return any(flag in transcript_lower for flag in red_flags)
