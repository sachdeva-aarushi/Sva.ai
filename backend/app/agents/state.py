from enum import Enum
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from pydantic import BaseModel, Field


class OrchestratorState(str, Enum):
    START = "START"
    INTAKE = "INTAKE"
    TRIAGE = "TRIAGE"
    IDLE = "IDLE"
    EMERGENCY_ACTIVE = "EMERGENCY_ACTIVE"
    CRISIS_SUPPORT = "CRISIS_SUPPORT"
    REDIRECT = "REDIRECT"
    MATCHING = "MATCHING"
    BOOKING = "BOOKING"
    CONFIRMED = "CONFIRMED"


class SafetyLevel(str, Enum):
    NONE = "NONE"
    SUSPECT = "SUSPECT"
    EMERGENCY = "EMERGENCY"
    CRISIS_MENTAL = "CRISIS_MENTAL"


class SafetyVerdict(BaseModel):
    level: SafetyLevel = SafetyLevel.NONE
    rules_hit: List[str] = Field(default_factory=list)
    category: str = "none"
    confidence: float = 1.0


class IntentType(str, Enum):
    HEALTH_NEED = "HEALTH_NEED"
    EMERGENCY = "EMERGENCY"
    MENTAL_HEALTH = "MENTAL_HEALTH"
    BOOK_CAREGIVER = "BOOK_CAREGIVER"
    STATUS_CHECK = "STATUS_CHECK"
    GREETING = "GREETING"
    APP_HELP = "APP_HELP"
    OFF_TOPIC = "OFF_TOPIC"
    INJECTION = "INJECTION"
    UNCLEAR = "UNCLEAR"


class IntentVerdict(BaseModel):
    intent: IntentType = IntentType.HEALTH_NEED
    help_type: str = "self"  # "self" or "other"
    for_whom: Optional[str] = None
    wants_booking: bool = False
    in_scope: bool = True


class IntakeResult(BaseModel):
    extracted_symptoms: List[Dict[str, Any]] = Field(default_factory=list)
    slots: Dict[str, Any] = Field(default_factory=dict)
    next_question: Optional[str] = None
    question_id: Optional[str] = None
    quick_replies: List[str] = Field(default_factory=list)
    is_complete: bool = False


class TriageResult(BaseModel):
    care_type: str  # paramedic_home_visit, nurse, gp_teleconsult, specialist, emergency_referral
    urgency: str    # routine, same_day, immediate
    red_flags: List[str] = Field(default_factory=list)
    reasoning: str = ""
    confidence: float = 1.0
    follow_up_question: Optional[str] = None


class VerifierResult(BaseModel):
    passed: bool
    reasons: List[str] = Field(default_factory=list)
    sanitized_reply: Optional[str] = None


class ConversationState(BaseModel):
    conversation_id: str
    user_id: str
    fsm_state: OrchestratorState = OrchestratorState.START
    profile: Dict[str, Any] = Field(default_factory=lambda: {"audience": "general", "language": "en", "age": 30})
    language: str = "en"  # "en", "hi", "hinglish"
    location: Dict[str, Any] = Field(default_factory=dict)
    extracted_symptoms: List[Dict[str, Any]] = Field(default_factory=list)
    slots: Dict[str, Any] = Field(default_factory=dict)
    questions_asked: List[str] = Field(default_factory=list)
    wants_booking: bool = False
    triage_assessment: Optional[Dict[str, Any]] = None
    incident_id: Optional[str] = None
    # history stores last N turns as {"role": ..., "content": ...} dicts
    # for safety-gate multi-turn context window
    history: List[Dict[str, str]] = Field(default_factory=list)
    turn_count: int = 0
    llm_errors: int = 0   # counts LLM failures/timeouts for session observability
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def append_history(self, role: str, content: str, max_turns: int = 20) -> None:
        """Append a turn to history, pruning oldest to keep at most max_turns * 2 entries."""
        self.history.append({"role": role, "content": content})
        if len(self.history) > max_turns * 2:
            self.history = self.history[-(max_turns * 2):]


class ChatResponse(BaseModel):
    reply: str
    quick_replies: List[str] = Field(default_factory=list)
    state: str
    conversation_id: str = ""          # echoed so any device can resume the session
    turn_count: int = 0                # current turn number in this conversation
    follow_up_question: Optional[str] = None
    triage: Optional[Dict[str, Any]] = None
    emergency: Optional[Dict[str, Any]] = None
    caregivers: Optional[List[Dict[str, Any]]] = None
