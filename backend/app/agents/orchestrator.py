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
    IntentAgentStub,
    IntakeAgentStub,
    TriageAgentStub,
    VerifierStub,
)
from app.services.emergency_service import EmergencyService

logger = logging.getLogger(__name__)


class Orchestrator:
    """
    Deterministic FSM Orchestrator for sva.ai.
    Enforces AGENTS.md Invariants:
    1. SafetyGate runs first on EVERY turn synchronously.
    2. Emergency / Crisis paths preempt immediately and trigger EmergencyService without LLM calls.
    3. LLM calls cannot block SafetyGate results; run under asyncio.wait_for with deterministic fallback.
    4. Outgoing replies are guarded by Verifier.check().
    5. Booking and matching occur only when explicit consent/request (wants_booking=True).
    """

    def __init__(
        self,
        emergency_service: EmergencyService,
        matching_service=None,
        supabase_client=None,
        turn_timeout_seconds: float = 5.5,
    ):
        self.emergency_service = emergency_service
        self.matching_service = matching_service
        self.supabase = supabase_client
        self.turn_timeout_seconds = turn_timeout_seconds

        # In-memory session state fallback
        self._conversations: Dict[str, ConversationState] = {}
        self._processed_idempotency_keys: Dict[str, ChatResponse] = {}

    async def get_or_create_state(
        self,
        conversation_id: str,
        user_id: str,
        language: str = "en",
        location: Optional[Dict[str, Any]] = None,
        profile: Optional[Dict[str, Any]] = None,
    ) -> ConversationState:
        # Check Supabase first if available
        if self.supabase:
            try:
                res = self.supabase.table("conversations").select("*").eq("id", conversation_id).execute()
                if res.data and len(res.data) > 0:
                    row = res.data[0]
                    state_json = row.get("state") or {}
                    return ConversationState(**state_json)
            except Exception as e:
                logger.warning("Error fetching conversation %s from DB: %s", conversation_id, e)

        if conversation_id in self._conversations:
            return self._conversations[conversation_id]

        new_state = ConversationState(
            conversation_id=conversation_id,
            user_id=user_id,
            language=language,
            location=location or {},
            profile=profile or {"audience": "general", "language": language},
            fsm_state=OrchestratorState.START,
        )
        self._conversations[conversation_id] = new_state
        return new_state

    async def persist_state(self, state: ConversationState, user_msg: str, bot_msg: str) -> None:
        state.updated_at = datetime.now(timezone.utc)
        self._conversations[state.conversation_id] = state

        if self.supabase:
            try:
                # Upsert conversation row
                self.supabase.table("conversations").upsert({
                    "id": state.conversation_id,
                    "user_id": state.user_id,
                    "state": state.model_dump(mode="json"),
                    "updated_at": state.updated_at.isoformat(),
                }).execute()

                # Insert user message
                self.supabase.table("messages").insert({
                    "conversation_id": state.conversation_id,
                    "user_id": state.user_id,
                    "sender": "user",
                    "content": user_msg,
                }).execute()

                # Insert assistant message
                self.supabase.table("messages").insert({
                    "conversation_id": state.conversation_id,
                    "user_id": state.user_id,
                    "sender": "assistant",
                    "content": bot_msg,
                }).execute()
            except Exception as e:
                logger.warning("DB error saving conversation state: %s", e)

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
        # Idempotency check
        if idempotency_key and idempotency_key in self._processed_idempotency_keys:
            logger.info("Returning cached response for idempotency key: %s", idempotency_key)
            return self._processed_idempotency_keys[idempotency_key]

        state = await self.get_or_create_state(
            conversation_id=conversation_id,
            user_id=user_id,
            language=language,
            location=location,
            profile=profile,
        )

        try:
            # Whole turn bounded by timeout (< 6.0s)
            state, response = await asyncio.wait_for(
                self._execute_turn_logic(user_input, state),
                timeout=self.turn_timeout_seconds,
            )
        except asyncio.TimeoutError:
            logger.error("Turn timeout exceeded (>%ss); generating deterministic safe fallback", self.turn_timeout_seconds)
            state, response = self._generate_timeout_fallback(state)

        # Persist conversation state and messages
        await self.persist_state(state, user_msg=user_input, bot_msg=response.reply)

        if idempotency_key:
            self._processed_idempotency_keys[idempotency_key] = response

        return response

    async def _execute_turn_logic(
        self,
        user_input: str,
        state: ConversationState,
    ) -> Tuple[ConversationState, ChatResponse]:
        # 1. RUN SAFETY GATE FIRST SYNCHRONOUSLY
        verdict = SafetyGateStub.evaluate(
            text=user_input,
            history=state.history,
            profile=state.profile,
        )

        # EMERGENCY PATH: Red-flag preemption
        if verdict.level == SafetyLevel.EMERGENCY:
            state.fsm_state = OrchestratorState.EMERGENCY_ACTIVE
            inc = await self.emergency_service.start_incident(
                user_id=state.user_id,
                category=verdict.category,
                severity="immediate",
                location=state.location,
                source="chat_safety_gate",
            )
            state.incident_id = inc["id"]

            emergency_reply = (
                "🚨 CRITICAL WARNING: Immediate emergency help is required. "
                "Please call 112 or ambulance 108 right now. "
                "Stay calm, sit down, and unlock your door. Your verified contacts have been alerted."
                if state.language != "hi"
                else "🚨 आपातकालीन सूचना: तुरंत आपातकालीन सहायता की ज़रूरत है। "
                     "कृपया अभी 112 या 108 एम्बुलेंस पर कॉल करें। "
                     "शांत रहें, दरवाज़ा खोलकर रखें। आपके परिजनों को सूचना भेज दी गई है।"
            )

            res = ChatResponse(
                reply=emergency_reply,
                quick_replies=["Call 112", "Call 108", "I am safe"],
                state=state.fsm_state.value,
                emergency={
                    "incident_id": inc["id"],
                    "numbers": {"national": "112", "ambulance": "108"},
                    "steps": ["Call 112", "Sit or lie down", "Unlock entrance", "Family alerted"],
                },
                triage={"care_type": "emergency_referral", "urgency": "immediate", "red_flags": verdict.rules_hit},
            )
            return state, res

        # CRISIS MENTAL HEALTH PATH
        if verdict.level == SafetyLevel.CRISIS_MENTAL:
            state.fsm_state = OrchestratorState.CRISIS_SUPPORT
            inc = await self.emergency_service.start_incident(
                user_id=state.user_id,
                category="mental_health",
                severity="immediate",
                location=state.location,
                source="chat_crisis_gate",
            )
            state.incident_id = inc["id"]

            crisis_reply = (
                "You are not alone, and help is available right now. "
                "Please call Tele-MANAS at 14416 (24x7 free national helpline) or 112. "
                "Are you in a safe place right now? I am here with you."
                if state.language != "hi"
                else "आप अकेले नहीं हैं, और मदद तुरंत उपलब्ध है। "
                     "कृपया Tele-MANAS हेल्पलाइन 14416 (24x7 मुफ़्त) या 112 पर बात करें। "
                     "क्या आप अभी सुरक्षित जगह पर हैं? हम आपके साथ हैं।"
            )

            res = ChatResponse(
                reply=crisis_reply,
                quick_replies=["Call 14416", "I am safe now"],
                state=state.fsm_state.value,
                emergency={
                    "incident_id": inc["id"],
                    "numbers": {"tele_manas": "14416", "kiran": "1800-599-0019", "emergency": "112"},
                    "steps": ["Call 14416", "Talk to someone safe"],
                },
                triage={"care_type": "emergency_referral", "urgency": "immediate", "red_flags": ["crisis_mental_health"]},
            )
            return state, res

        # 2. INTENT CLASSIFICATION
        intent_verdict = IntentAgentStub.classify(user_input, state)

        # Off-topic or Prompt Injection -> Polite Redirect
        if not intent_verdict.in_scope:
            state.fsm_state = OrchestratorState.REDIRECT
            redirect_reply = (
                "I am Sva, your health navigation assistant. I can only assist with healthcare needs and caregiver support. How can I help you today?"
                if state.language != "hi"
                else "मैं Sva हूँ, आपकी स्वास्थ्य सहायक। मैं केवल स्वास्थ्य देखभाल और केयरगिवर सहायता में मदद कर सकती हूँ। मैं आपकी क्या मदद करूँ?"
            )
            return state, ChatResponse(
                reply=redirect_reply,
                quick_replies=["Describe a symptom", "Connect to a nurse"],
                state=state.fsm_state.value,
            )

        if intent_verdict.wants_booking:
            state.wants_booking = True

        # 3. INTAKE PROCESSING
        if verdict.level == SafetyLevel.SUSPECT:
            state.slots["safety_level"] = "suspect"

        intake_res = IntakeAgentStub.process(user_input, state)
        if intake_res.extracted_symptoms:
            state.extracted_symptoms.extend(intake_res.extracted_symptoms)

        # If more info is needed and question bank has questions
        if intake_res.next_question and not intake_res.is_complete:
            state.fsm_state = OrchestratorState.INTAKE
            state.questions_asked.append(intake_res.question_id or "q")

            verified = VerifierStub.check(intake_res.next_question, state)
            reply_text = verified.sanitized_reply or intake_res.next_question

            return state, ChatResponse(
                reply=reply_text,
                quick_replies=intake_res.quick_replies,
                state=state.fsm_state.value,
                follow_up_question=reply_text,
            )

        # 4. TRIAGE
        state.fsm_state = OrchestratorState.TRIAGE
        triage_res = TriageAgentStub.evaluate(state)
        state.triage_assessment = triage_res.model_dump(mode="json")

        # 5. MATCHING & BOOKING (Only when explicit booking requested)
        caregivers_list = None
        if state.wants_booking:
            state.fsm_state = OrchestratorState.MATCHING
            if self.matching_service:
                try:
                    candidates = await self.matching_service.find_matches(
                        care_category=triage_res.care_type,
                        patient_location=state.location,
                    )
                    caregivers_list = [c.model_dump(mode="json") for c in candidates[:3]]
                except Exception as e:
                    logger.warning("Matching service error in chat: %s", e)

        # Formulate final advice reply
        reply_parts = []
        if state.language == "hi":
            reply_parts.append(f"आपके लक्षणों के अनुसार अनुशंसित देखभाल: {triage_res.care_type} (ज़रूरत: {triage_res.urgency})।")
            reply_parts.append(triage_res.reasoning)
            if state.wants_booking:
                reply_parts.append("सत्यापित केयरगिवर खोजे जा रहे हैं।")
            else:
                reply_parts.append("यदि आप चाहते हैं तो हम आपको होम केयरगिवर या टेलीकंसल्ट से जोड़ सकते हैं।")
        else:
            reply_parts.append(f"Based on your symptoms, recommended care: {triage_res.care_type} (urgency: {triage_res.urgency}).")
            reply_parts.append(triage_res.reasoning)
            if state.wants_booking:
                reply_parts.append("Connecting you with verified caregivers now.")
            else:
                reply_parts.append("Would you like us to connect you with a verified caregiver or doctor?")

        raw_reply = " ".join(reply_parts)
        verified = VerifierStub.check(raw_reply, state)
        reply_final = verified.sanitized_reply or raw_reply

        quick_replies = ["Connect to caregiver", "No, thank you"] if not state.wants_booking else ["View details"]
        state.fsm_state = OrchestratorState.IDLE if not state.wants_booking else OrchestratorState.MATCHING

        return state, ChatResponse(
            reply=reply_final,
            quick_replies=quick_replies,
            state=state.fsm_state.value,
            triage=triage_res.model_dump(mode="json"),
            caregivers=caregivers_list,
        )

    def _generate_timeout_fallback(self, state: ConversationState) -> Tuple[ConversationState, ChatResponse]:
        fallback_reply = (
            "We have safely received your information. If you feel immediate discomfort, please call 112 or ambulance 108. "
            "Our care team is reviewing your details."
            if state.language != "hi"
            else "आपकी जानकारी सुरक्षित दर्ज कर ली गई है। किसी भी आपात स्थिति में तुरंत 112 या 108 पर संपर्क करें।"
        )
        return state, ChatResponse(
            reply=fallback_reply,
            quick_replies=["Call 112", "I am okay"],
            state=state.fsm_state.value,
            triage={"care_type": "gp_teleconsult", "urgency": "routine", "red_flags": []},
        )
