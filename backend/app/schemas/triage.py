from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel

from app.domain.enums import CareCategory, UrgencyLevel
from app.domain.models import EmergencySafetyPlan


class TriageAssessmentRequest(BaseModel):
    case_id: str


class TriageAssessmentResponse(BaseModel):
    case_id: str
    care_category: CareCategory
    urgency: UrgencyLevel
    is_emergency: bool
    red_flags: List[str]
    reasoning: str
    recommended_action: str
    safety_escalation: Optional[EmergencySafetyPlan] = None
    follow_up_questions: List[str]
    disclaimer: str = (
        "Notice: sva.ai is an intelligent care navigation and triage assistant, "
        "not a replacement for licensed medical diagnosis or emergency services."
    )
    created_at: datetime
