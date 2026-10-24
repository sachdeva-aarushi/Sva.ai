"""
POST /api/v1/carecompass  — Hackathon CareCompass contract adapter.

Accepts a single free-text message (in English / Hindi / Hinglish) plus
optional metadata and returns the structured triage prediction required by
the hackathon evaluator contract:

  {
    "care_type":  <ContractCareType>,
    "urgency":    <ContractUrgency>,
    "red_flags":  [<str>, ...],
    "reasoning":  <str>,
    "emergency":  true | false,
    "confidence": 0.0..1.0
  }

Safety invariants (from AGENTS.md):
  - Emergency path triggers even in this batch endpoint (response + flag, no auto-dial).
  - LLM fallback stub used; final_urgency = max(rules, llm) never de-escalates.
  - No diagnosis/drug/probability language in output (VerifierStub gate).
  - Out-of-scope input returns polite redirect with care_type=null.
"""
from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Optional, List

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.agents.state import ConversationState, OrchestratorState
from app.agents.stubs import SafetyGateStub, IntentAgentStub, IntakeAgentStub, TriageAgentStub, VerifierStub
from app.agents.state import SafetyLevel
from app.domain.contract import ContractCareType, ContractUrgency

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/carecompass", tags=["CareCompass Hackathon Adapter"])


# ─────────────────────── Request / Response Schemas ──────────────────────────

class CareCompassRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000, description="User input text (English / Hindi / Hinglish)")
    language: str = Field(default="en", description="'en' | 'hi' | 'hinglish'")
    audience: Optional[str] = Field(default="general", description="'elder' | 'youth' | 'adult' | 'general'")
    age: Optional[int] = Field(default=None, ge=0, le=130)
    location: Optional[dict] = Field(default=None)
    conversation_id: Optional[str] = Field(default=None, description="Reuse a session (multi-turn)")


class CareCompassResponse(BaseModel):
    care_type: Optional[str] = Field(None, description="ContractCareType value or null if out-of-scope")
    urgency: Optional[str] = Field(None, description="ContractUrgency value or null if out-of-scope")
    red_flags: List[str] = Field(default_factory=list)
    reasoning: str = ""
    emergency: bool = False
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    in_scope: bool = True
    redirect_message: Optional[str] = None
    conversation_id: str = ""


# ──────────────────────────── Endpoint ────────────────────────────────────────

@router.post("", response_model=CareCompassResponse, summary="Hackathon CareCompass triage prediction")
async def predict_care(request: CareCompassRequest) -> CareCompassResponse:
    """
    Synchronous triage prediction endpoint for the hackathon evaluator.

    Pipeline (mirrors Orchestrator FSM without persistence or booking):
      SafetyGate → Intent → Intake → Triage → Verifier

    Safety invariants are preserved:
      - EMERGENCY / CRISIS_MENTAL → returns immediately with emergency=True
      - Off-topic / injection → returns in_scope=False with redirect message
      - final_urgency = max(rules, triage stub) — never de-escalated
    """
    conv_id = request.conversation_id or str(uuid.uuid4())
    profile: dict = {
        "audience": request.audience or "general",
        "language": request.language,
        "age": request.age or 0,
    }
    state = ConversationState(
        conversation_id=conv_id,
        user_id="carecompass_batch",
        language=request.language,
        location=request.location or {},
        profile=profile,
        fsm_state=OrchestratorState.START,
    )

    # 1. Safety Gate — deterministic, synchronous, <10 ms
    verdict = SafetyGateStub.evaluate(
        text=request.message,
        history=state.history,
        profile=profile,
    )

    if verdict.level == SafetyLevel.EMERGENCY:
        return CareCompassResponse(
            care_type=ContractCareType.EMERGENCY_REFERRAL,
            urgency=ContractUrgency.IMMEDIATE,
            red_flags=verdict.rules_hit,
            reasoning="Immediate life-threatening red-flag detected by safety gate (deterministic rules).",
            emergency=True,
            confidence=1.0,
            in_scope=True,
            conversation_id=conv_id,
        )

    if verdict.level == SafetyLevel.CRISIS_MENTAL:
        return CareCompassResponse(
            care_type=ContractCareType.EMERGENCY_REFERRAL,
            urgency=ContractUrgency.IMMEDIATE,
            red_flags=verdict.rules_hit,
            reasoning="Mental health crisis detected. Refer to Tele-MANAS (14416) or 112 immediately.",
            emergency=True,
            confidence=1.0,
            in_scope=True,
            conversation_id=conv_id,
        )

    # 2. Intent — off-topic / injection → polite redirect
    intent_verdict = IntentAgentStub.classify(request.message, state)
    if not intent_verdict.in_scope:
        return CareCompassResponse(
            care_type=None,
            urgency=None,
            red_flags=[],
            reasoning="Input appears out-of-scope or potentially adversarial.",
            emergency=False,
            confidence=1.0,
            in_scope=False,
            redirect_message=(
                "I am Sva, your health navigation assistant. "
                "I can only assist with healthcare needs and caregiver support. How can I help you today?"
            ),
            conversation_id=conv_id,
        )

    # 3. Intake — extract symptoms silently (no question loop in batch mode)
    intake_res = IntakeAgentStub.process(request.message, state)
    state.extracted_symptoms.extend(intake_res.extracted_symptoms or [])
    if verdict.level == SafetyLevel.SUSPECT:
        state.slots["safety_level"] = "suspect"

    # 4. Triage — deterministic stub; returns ContractCareType / ContractUrgency strings
    triage_res = TriageAgentStub.evaluate(state)

    # Safety invariant: urgency only ever escalates from rules → triage
    _urgency_rank = {ContractUrgency.ROUTINE: 0, ContractUrgency.SAME_DAY: 1, ContractUrgency.IMMEDIATE: 2}
    rules_urgency = ContractUrgency.SAME_DAY if verdict.level == SafetyLevel.SUSPECT else ContractUrgency.ROUTINE
    triage_urgency = ContractUrgency(triage_res.urgency)
    final_urgency = (
        triage_urgency
        if _urgency_rank.get(triage_urgency, 0) >= _urgency_rank.get(rules_urgency, 0)
        else rules_urgency
    )

    # 5. Verifier output guard — strip diagnoses / drug names / probabilities
    verified = VerifierStub.check(triage_res.reasoning, state)
    safe_reasoning = verified.sanitized_reply or triage_res.reasoning

    return CareCompassResponse(
        care_type=triage_res.care_type,
        urgency=final_urgency.value,
        red_flags=triage_res.red_flags,
        reasoning=safe_reasoning,
        emergency=False,
        confidence=triage_res.confidence,
        in_scope=True,
        conversation_id=conv_id,
    )
