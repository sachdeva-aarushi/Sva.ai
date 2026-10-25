r"""
backend/app/agents/orchestrator.py

Deterministic FSM Orchestrator for sva.ai.

State machine (from SVA_BUILD_PLAN.md §2.2):
  START -> INTAKE -> TRIAGE -> IDLE
                          \-> MATCHING -> BOOKING -> CONFIRMED
  any state -> EMERGENCY_ACTIVE  (preemption by SafetyGate)
  any state -> CRISIS_SUPPORT    (preemption by SafetyGate)
  any state -> REDIRECT          (off-topic / injection)

AGENTS.md safety invariants enforced here:
  1. SafetyGate runs FIRST, synchronously, on EVERY turn.  No LLM before gate.
  2. Emergency / crisis paths call emergency_service.start_incident; no LLM.
  3. LLM calls (future) run under asyncio.wait_for(timeout=4s) + deterministic fallback.
  4. Matching / booking only when state.wants_booking is explicitly True.
  5. Every outgoing reply passes VerifierStub.check(); on failure the template fallback is returned.
  6. Conversation state (including history) is persisted to Supabase after each turn.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Optional, Dict, Any, Tuple
from datetime import datetime, timezone

from app.agents.state import (
    OrchestratorState,
    SafetyLevel,
    ConversationState,
    ChatResponse,
)
from app.agents.stubs import (
    SafetyGateStub,
    IntakeAgentStub,
    TriageAgentStub,
)
from app.agents.intent import IntentAgent
from app.agents.verifier import Verifier
from app.services.emergency_service import EmergencyService

logger = logging.getLogger(__name__)

# Maximum wall-clock time for one chat turn (Safety Gate excluded — it's sync).
TURN_TIMEOUT_SECONDS = 5.5

# Keep at most this many {role, content} entries in history (20 turns = 40 entries).
HISTORY_MAX_TURNS = 20


class Orchestrator:
    """
    Deterministic FSM Orchestrator.

    Constructor arguments:
      emergency_service  — EmergencyService (required)
      matching_service   — optional async matching service
      supabase_client    — optional Supabase client for state persistence
      turn_timeout_seconds — cap on total turn duration excluding SafetyGate
      intent_agent       — optional IntentAgent (defaults to IntentAgent())
    """

    def __init__(
        self,
        emergency_service: EmergencyService,
        matching_service=None,
        supabase_client=None,
        turn_timeout_seconds: float = TURN_TIMEOUT_SECONDS,
        intent_agent: Optional[IntentAgent] = None,
    ):
        self.emergency_service = emergency_service
        self.matching_service = matching_service
        self.supabase = supabase_client
        self.turn_timeout_seconds = turn_timeout_seconds
        self.intent_agent = intent_agent or IntentAgent()

        # In-memory fallback store (used when Supabase is unavailable)
        self._conversations: Dict[str, ConversationState] = {}
        # Idempotency cache: key -> ChatResponse
        self._idempotency_cache: Dict[str, ChatResponse] = {}

    # ──────────────────────────── State I/O ──────────────────────────────────

    async def _load_state(
        self,
        conversation_id: str,
        user_id: str,
        language: str,
        location: Optional[Dict[str, Any]],
        profile: Optional[Dict[str, Any]],
    ) -> ConversationState:
        """Load persisted state from Supabase, falling back to in-memory store."""
        if self.supabase:
            try:
                res = (
                    self.supabase
                    .table("conversations")
                    .select("state")
                    .eq("id", conversation_id)
                    .execute()
                )
                if res.data:
                    return ConversationState(**res.data[0]["state"])
            except Exception as exc:
                logger.warning("Supabase load error conv=%s: %s", conversation_id, exc)

        if conversation_id in self._conversations:
            return self._conversations[conversation_id]

        return ConversationState(
            conversation_id=conversation_id,
            user_id=user_id,
            language=language,
            location=location or {},
            profile=profile or {"audience": "general", "language": language},
            fsm_state=OrchestratorState.START,
        )

    async def _save_state(
        self,
        state: ConversationState,
        user_msg: str,
        bot_msg: str,
    ) -> None:
        """Persist updated state + messages to Supabase and in-memory cache."""
        state.updated_at = datetime.now(timezone.utc)
        self._conversations[state.conversation_id] = state

        if self.supabase:
            try:
                self.supabase.table("conversations").upsert({
                    "id": state.conversation_id,
                    "user_id": state.user_id,
                    "state": state.model_dump(mode="json"),
                    "updated_at": state.updated_at.isoformat(),
                }).execute()

                self.supabase.table("messages").insert([
                    {
                        "conversation_id": state.conversation_id,
                        "user_id": state.user_id,
                        "sender": "user",
                        "content": user_msg,
                    },
                    {
                        "conversation_id": state.conversation_id,
                        "user_id": state.user_id,
                        "sender": "assistant",
                        "content": bot_msg,
                    },
                ]).execute()
            except Exception as exc:
                logger.warning("Supabase save error conv=%s: %s", state.conversation_id, exc)

    # ──────────────────────────── Public API ─────────────────────────────────

    async def handle_turn(
        self,
        user_input: str,
        conversation_id: str,
        user_id: str,
        language: str = "en",
        location: Optional[Dict[str, Any]] = None,
        profile: Optional[Dict[str, Any]] = None,
        idempotency_key: Optional[str] = None,
    ) -> ChatResponse:
        """
        Process one chat turn and return a ChatResponse.

        The SafetyGate runs synchronously before the async timeout wrapper so
        that an emergency is *never* delayed by LLM latency.
        """
        # 1. Idempotency check — return cached response for duplicate requests
        if idempotency_key and idempotency_key in self._idempotency_cache:
            logger.info("Idempotency hit key=%s conv=%s", idempotency_key, conversation_id)
            return self._idempotency_cache[idempotency_key]

        # 2. Load conversation state
        state = await self._load_state(
            conversation_id=conversation_id,
            user_id=user_id,
            language=language,
            location=location,
            profile=profile,
        )

        # 3. Accumulate user turn in history BEFORE safety gate so gate sees context
        state.append_history("user", user_input, HISTORY_MAX_TURNS)
        state.turn_count += 1

        # 4. Run SafetyGate SYNCHRONOUSLY — must never be awaited under a timeout
        verdict = SafetyGateStub.evaluate(
            text=user_input,
            history=state.history,
            profile=state.profile,
        )

        # 5. If emergency/crisis → preempt immediately without entering async block
        if verdict.level in (SafetyLevel.EMERGENCY, SafetyLevel.CRISIS_MENTAL):
            state, response = await self._handle_safety_preemption(verdict, state, user_input=user_input)
        else:
            # 6. The rest of the pipeline runs under a wall-clock timeout
            try:
                state, response = await asyncio.wait_for(
                    self._pipeline(user_input, verdict, state),
                    timeout=self.turn_timeout_seconds,
                )
            except asyncio.TimeoutError:
                logger.error(
                    "Turn timeout >%.1fs conv=%s turn=%d",
                    self.turn_timeout_seconds, conversation_id, state.turn_count,
                )
                state.llm_errors += 1
                state, response = self._timeout_fallback(state)

        # 7. Append assistant reply to history
        state.append_history("assistant", response.reply, HISTORY_MAX_TURNS)

        # 8. Attach metadata to response
        response.conversation_id = state.conversation_id
        response.turn_count = state.turn_count

        # 9. Persist state and messages
        await self._save_state(state, user_input, response.reply)

        # 10. Cache for idempotency
        if idempotency_key:
            self._idempotency_cache[idempotency_key] = response

        return response

    # ─────────────────────── Safety preemption ───────────────────────────────

    async def _handle_safety_preemption(
        self,
        verdict,
        state: ConversationState,
        user_input: str = "",
    ) -> Tuple[ConversationState, ChatResponse]:
        """Handle EMERGENCY and CRISIS_MENTAL gate hits — zero LLM calls."""

        # Start incident (outbox-based; no LLM inside EmergencyService)
        try:
            inc = await self.emergency_service.start_incident(
                user_id=state.user_id,
                category=verdict.category,
                severity="immediate",
                location=state.location,
                source="chat_safety_gate",
            )
            incident_id = inc["id"]
        except Exception as exc:
            logger.error("EmergencyService.start_incident failed: %s", exc)
            incident_id = "unknown"

        is_hi = state.language == "hi"

        if verdict.level == SafetyLevel.EMERGENCY:
            state.fsm_state = OrchestratorState.EMERGENCY_ACTIVE
            state.incident_id = incident_id
            reply = (
                "🚨 आपातकालीन सूचना: तुरंत मदद की ज़रूरत है। "
                "कृपया अभी 112 या 108 एम्बुलेंस पर कॉल करें। "
                "शांत रहें, दरवाज़ा खोलकर रखें। आपके परिजनों को सूचना भेज दी गई है।"
                if is_hi else
                "🚨 EMERGENCY: Immediate help required. "
                "Please call 112 (national emergency) or 108 (ambulance) RIGHT NOW. "
                "Stay calm, sit or lie down, and unlock your door. "
                "Your verified contacts have been alerted."
            )
            return state, ChatResponse(
                reply=reply,
                quick_replies=["Call 112", "Call 108", "I am safe now"],
                state=state.fsm_state.value,
                triage={
                    "care_type": "emergency_referral",
                    "urgency": "immediate",
                    "red_flags": verdict.rules_hit,
                    "reasoning": "Immediate life-threatening red-flag detected (deterministic rules).",
                },
                emergency={
                    "incident_id": incident_id,
                    "numbers": {"national": "112", "ambulance": "108"},
                    "steps": [
                        "Call 112 immediately",
                        "Sit or lie down safely",
                        "Unlock entrance door",
                        "Stay on the line",
                        "Verified contacts alerted",
                    ],
                },
            )

        # CRISIS_MENTAL
        from app.agents.mental_health import MentalHealthAgent, MentalHealthLevel
        mh_assessment = MentalHealthAgent.evaluate(user_input, state)

        state.fsm_state = OrchestratorState.CRISIS_SUPPORT
        state.incident_id = incident_id

        if mh_assessment.needs_checkin:
            state.slots["checkin_scheduled"] = "1h"
        if mh_assessment.offer_trusted_contact:
            state.slots["trusted_contact_offered"] = "true"

        # Crisis path MUST NEVER offer booking as first action
        quick_replies = [q for q in mh_assessment.quick_replies if "book" not in q.lower()]

        return state, ChatResponse(
            reply=mh_assessment.reply_text,
            quick_replies=quick_replies,
            state=state.fsm_state.value,
            triage={
                "care_type": mh_assessment.recommended_care_type or "emergency_referral",
                "urgency": mh_assessment.urgency,
                "red_flags": mh_assessment.triggers or verdict.rules_hit,
                "reasoning": f"Mental health {mh_assessment.level.value} detected (deterministic rules).",
            },
            emergency={
                "incident_id": incident_id,
                "numbers": mh_assessment.helplines or {
                    "tele_manas": "14416 (verify before demo)",
                    "kiran": "1800-599-0019 (verify before demo)",
                    "emergency": "112 (verify before demo)",
                },
                "steps": [
                    "Call Tele-MANAS 14416",
                    "Talk to someone you trust",
                    "Stay in a safe place",
                    "Unlock door for help",
                ],
            },
        )

    # ─────────────────────── Main pipeline ───────────────────────────────────

    async def _pipeline(
        self,
        user_input: str,
        verdict,
        state: ConversationState,
    ) -> Tuple[ConversationState, ChatResponse]:
        """
        Intent → Intake → Triage → (Matching if requested) pipeline.
        Runs under asyncio.wait_for — must not block > turn_timeout_seconds.
        """
        is_hi = state.language == "hi"

        # ── 1. Intent classification ─────────────────────────────────────────
        intent_verdict = await self.intent_agent.evaluate(user_input, state)

        if not intent_verdict.in_scope:
            state.fsm_state = OrchestratorState.REDIRECT
            redirect_reply = (
                "मैं Sva हूँ — आपकी स्वास्थ्य सहायक। "
                "मैं केवल स्वास्थ्य देखभाल और केयरगिवर सहायता में मदद कर सकती हूँ। "
                "मैं आपकी क्या मदद करूँ?"
                if is_hi else
                "I am Sva, your health navigation assistant. "
                "I can only assist with healthcare needs and caregiver support. "
                "How can I help you today?"
            )
            return state, ChatResponse(
                reply=redirect_reply,
                quick_replies=["Describe a symptom", "Connect to a nurse"],
                state=state.fsm_state.value,
            )

        if intent_verdict.wants_booking:
            state.wants_booking = True

        # ── 2. Mark suspect safety level in slots ────────────────────────────
        if verdict.level == SafetyLevel.SUSPECT:
            state.slots["safety_level"] = "suspect"

        # ── 3. Intake — extract slots, ask next question if needed ────────────
        intake_res = IntakeAgentStub.process(user_input, state)
        if intake_res.extracted_symptoms:
            state.extracted_symptoms.extend(intake_res.extracted_symptoms)

        if intake_res.next_question and not intake_res.is_complete:
            state.fsm_state = OrchestratorState.INTAKE
            if intake_res.question_id:
                state.questions_asked.append(intake_res.question_id)

            verified = Verifier.check(intake_res.next_question, state)
            q_text = verified.sanitized_reply or intake_res.next_question

            return state, ChatResponse(
                reply=q_text,
                quick_replies=intake_res.quick_replies,
                state=state.fsm_state.value,
                follow_up_question=q_text,
            )

        # ── 4. Triage ─────────────────────────────────────────────────────────
        state.fsm_state = OrchestratorState.TRIAGE
        triage_res = TriageAgentStub.evaluate(state)
        state.triage_assessment = triage_res.model_dump(mode="json")

        # ── 5. Matching (only on explicit booking request) ────────────────────
        caregivers_list = None
        if state.wants_booking:
            state.fsm_state = OrchestratorState.MATCHING
            if self.matching_service:
                try:
                    candidates = await asyncio.wait_for(
                        self.matching_service.find_matches(
                            care_category=triage_res.care_type,
                            patient_location=state.location,
                        ),
                        timeout=3.0,
                    )
                    caregivers_list = [c.model_dump(mode="json") for c in candidates[:3]]
                except asyncio.TimeoutError:
                    logger.warning("Matching service timed out conv=%s", state.conversation_id)
                    state.llm_errors += 1
                except Exception as exc:
                    logger.warning("Matching service error conv=%s: %s", state.conversation_id, exc)

        # ── 6. Build reply ────────────────────────────────────────────────────
        if is_hi:
            parts = [
                f"आपके लक्षणों के अनुसार अनुशंसित देखभाल: {triage_res.care_type} "
                f"(ज़रूरत: {triage_res.urgency})।",
                triage_res.reasoning,
                "सत्यापित केयरगिवर खोजे जा रहे हैं।"
                if state.wants_booking else
                "यदि आप चाहते हैं तो हम आपको होम केयरगिवर या टेलीकंसल्ट से जोड़ सकते हैं।",
            ]
        else:
            parts = [
                f"Based on your symptoms, recommended care: {triage_res.care_type} "
                f"(urgency: {triage_res.urgency}).",
                triage_res.reasoning,
                "Connecting you with verified caregivers now."
                if state.wants_booking else
                "Would you like us to connect you with a verified caregiver or doctor?",
            ]

        raw_reply = " ".join(parts)
        verified = Verifier.check(raw_reply, state)
        final_reply = verified.sanitized_reply or raw_reply

        quick_replies = (
            ["View caregiver options", "Book now"]
            if state.wants_booking else
            ["Connect to caregiver", "No, thank you"]
        )
        if not state.wants_booking:
            state.fsm_state = OrchestratorState.IDLE

        return state, ChatResponse(
            reply=final_reply,
            quick_replies=quick_replies,
            state=state.fsm_state.value,
            triage=triage_res.model_dump(mode="json"),
            caregivers=caregivers_list,
        )

    # ─────────────────────── Timeout fallback ────────────────────────────────

    def _timeout_fallback(
        self, state: ConversationState
    ) -> Tuple[ConversationState, ChatResponse]:
        """
        Deterministic safe response when the pipeline exceeds turn_timeout_seconds.
        Urgency is conservatively set to same_day unless already escalated.
        """
        is_hi = state.language == "hi"
        fallback_reply = (
            "आपकी जानकारी सुरक्षित दर्ज कर ली गई है। "
            "किसी भी आपात स्थिति में तुरंत 112 या 108 पर संपर्क करें।"
            if is_hi else
            "We have safely received your information. "
            "If you feel immediate discomfort, please call 112 or ambulance 108. "
            "Our care team is reviewing your details."
        )
        return state, ChatResponse(
            reply=fallback_reply,
            quick_replies=["Call 112", "I am okay"],
            state=state.fsm_state.value,
            triage={
                "care_type": "gp_teleconsult",
                "urgency": "same_day",
                "red_flags": [],
                "reasoning": "Deterministic fallback — pipeline timeout.",
            },
        )
