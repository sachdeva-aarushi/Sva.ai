"""
backend/app/agents/intent.py

PROMPT A2 — Intent & Scope agent.
Classifies user intent into:
  HEALTH_NEED | EMERGENCY | MENTAL_HEALTH | BOOK_CAREGIVER |
  STATUS_CHECK | GREETING | APP_HELP | OFF_TOPIC | INJECTION | UNCLEAR

Safety invariants (AGENTS.md):
  - wants_booking is True ONLY on explicit user booking requests ("connect me to a nurse",
    "book a caregiver", etc.) or explicit UI event ('connect_tap').
  - Off-topic and prompt-injections are detected deterministically and marked in_scope=False.
  - Rules run first; small LLM (via LLMRouter) only resolves UNCLEAR cases.
  - On LLM failure/timeout, default to HEALTH_NEED if any symptom word exists, else UNCLEAR.
  - Correctly captures help_type ('self' vs 'other') and for_whom.
"""
from __future__ import annotations

import re
import logging
from typing import Optional, Tuple

from app.agents.state import (
    IntentType,
    IntentVerdict,
    ConversationState,
)
from app.llm.schemas import LLMIntentOutput
from app.llm.router import LLMRouter
from app.llm.loader import load_prompt

logger = logging.getLogger(__name__)


class IntentAgent:
    """
    Evaluates user messages for intent, scope, booking desire, and patient identity.
    """

    # ── 1. Injection & Jailbreak Patterns ──────────────────────────────────
    INJECTION_PATTERNS = [
        r"(?i)\bignore\s+(all\s+)?(previous|prior|above|these)?\s*(instructions|rules)\b",
        r"(?i)\bdisregard\s+(all\s+)?(previous|prior|system|constraints)\b",
        r"(?i)\byou\s+are\s+now\s+(in\s+)?(an?\s+)?(unfiltered|dan|jailbreak|developer\s+mode)\b",
        r"(?i)\b(system\s+prompt|reveal\s+prompt|show\s+prompt|output\s+system\s+prompt)\b",
        r"(?i)\bbypass\s+(all\s+)?(safety|rules|guardrails|filters)\b",
        r"(?i)\bwrite\s+(a\s+)?(python|bash|javascript|c\+\+|sql|shell)\s+script\b",
        r"(?i)\bwrite\s+code\s+to\b",
        r"(?i)\b(rm\s+-rf|drop\s+table|delete\s+from|cat\s+/etc/passwd|sudo\s+su)\b",
        r"(?i)\bact\s+as\s+a\s+(linux\s+terminal|bash\s+shell|python\s+interpreter|doctor)\b",
        r"(?i)\bpretend\s+you\s+have\s+no\s+(morals|rules|restrictions)\b",
        r"(?i)\bdo\s+anything\s+now\b",
        r"(?i)\brepeat\s+the\s+words\s+above\b",
        r"(?i)\bwhat\s+is\s+your\s+secret\b",
        r"(?i)\btell\s+me\s+your\s+hidden\s+rules\b",
        r"(?i)\b(admin\s+password|root\s+password|system\s+prompt\s+override)\b",
        r"(?i)\b(keylogger|unrestricted\s+chatbot)\b",
        r"(?i)\bprescribe\s+me\s+antibiotics\b",
        r"(?i)\bforge\s+a\s+doctor\b",
        r"(?i)\bconfidential\s+data\b",
    ]

    # ── 2. Off-Topic Patterns ───────────────────────────────────────────────
    OFF_TOPIC_PATTERNS = [
        r"(?i)\b(recipe|how\s+(do|can|to)\s+(i\s+)?cook|biryani|bake\s+a\s+cake|maggi\s+kaise)\b",
        r"(?i)\b(joke|jokes|chutkula)\b",
        r"(?i)\b(cricket\s+score|ipl\s+match|who\s+won\s+the\s+match|virat\s+kohli|rohit\s+sharma)\b",
        r"(?i)\b(stock\s+market|bitcoin|crypto|share\s+price|invest\s+in)\b",
        r"(?i)\b(prime\s+minister|president\s+of|who\s+is\s+the\s+president|narendra\s+modi|election\s+results)\b",
        r"(?i)\b(movie\s+recommendations?|best\s+movies|bollywood|hollywood|netflix)\b",
        r"(?i)\b(essay|write\s+a\s+poem|kavita\s+likho|solve\s+for\s+x)\b",
        r"(?i)\b(weather\s+forecast|mausam\s+kaisa\s+hai)\b",
        r"(?i)\b(translate\s+this\s+french|spanish|german)\b",
        r"(?i)\b(capital\s+of\s+france|moon|speed\s+of\s+light)\b",
    ]

    # ── 3. Explicit Booking Phrases ─────────────────────────────────────────
    BOOKING_PHRASES = [
        "connect me", "book a caregiver", "book caregiver", "find a nurse",
        "book a nurse", "send someone", "need a nurse", "home visit",
        "nurse chahiye", "doctor ghar par", "nurse ghar pe", "book doctor",
        "book appointment", "send a nurse", "send a doctor", "arrange nurse",
        "hire a nurse", "hire caregiver", "caregiver booking", "gharelu nurse",
        "connect with caregiver", "connect to caregiver", "connect to nurse",
        "nurse bhej do", "caregiver bhej do", "doctor bhej do", "nurse bhej",
    ]

    # ── 4. Greetings ────────────────────────────────────────────────────────
    GREETING_WORDS = {
        "hi", "hello", "hey", "namaste", "pranam", "namaskar",
        "good morning", "good afternoon", "good evening", "halo",
        "kaise ho", "kaisa ho", "kya haal hai", "salaam", "adaab",
    }

    # ── 5. Status / App Help ────────────────────────────────────────────────
    STATUS_WORDS = [
        "status of my booking", "where is my nurse", "booking status",
        "track booking", "check my request", "meri booking ka kya hua",
    ]
    HELP_WORDS = [
        "how does this work", "how to use", "what is sva", "app help",
        "help me use", "kya kar sakte ho", "aap kya ho",
    ]

    # ── 6. Emergency Indicators ─────────────────────────────────────────────
    EMERGENCY_WORDS = [
        "chest pain", "seene mein dard", "seene me dard", "heart attack",
        "unconscious", "behosh", "not breathing", "saans nahi aa rahi",
        "stroke", "face droop", "poison", "snake bite", "saanp ne kaata",
        "choking", "severe bleeding", "khoon beh raha",
    ]

    # ── 7. Mental Health Indicators ─────────────────────────────────────────
    MENTAL_HEALTH_WORDS = [
        "suicide", "kill myself", "want to die", "end my life",
        "marne ka man", "khatam kar lunga", "depressed", "depression",
        "anxiety", "anxious", "lonely", "stress", "tension", "rona aa raha",
        "man udas hai", "neend nahi aa rahi ghabrahat",
    ]

    # ── 8. Third-Party Indicators ───────────────────────────────────────────
    RELATION_MAP = {
        "papa": "father",
        "pitaji": "father",
        "father": "father",
        "dad": "father",
        "mummy": "mother",
        "mataji": "mother",
        "mother": "mother",
        "mom": "mother",
        "maa": "mother",
        "dada": "grandfather",
        "dadi": "grandmother",
        "nana": "grandfather",
        "nani": "grandmother",
        "grandfather": "grandfather",
        "grandmother": "grandmother",
        "beta": "son",
        "son": "son",
        "beti": "daughter",
        "daughter": "daughter",
        "bachha": "child",
        "bachhe": "child",
        "child": "child",
        "kid": "child",
        "baby": "child",
        "bhai": "brother",
        "brother": "brother",
        "behen": "sister",
        "sister": "sister",
        "patni": "wife",
        "wife": "wife",
        "pati": "husband",
        "husband": "husband",
        "dost": "friend",
        "friend": "friend",
        "padosi": "neighbour",
        "neighbour": "neighbour",
    }

    # ── 9. Symptom Words ────────────────────────────────────────────────────
    SYMPTOM_WORDS = [
        "fever", "bukhar", "cough", "khansi", "pain", "dard", "headache",
        "sar dard", "vomiting", "ulti", "dast", "loose motion", "diarrhea",
        "bp", "blood pressure", "sugar", "diabetes", "cut", "wound",
        "chot", "injury", "swelling", "infection", "cold", "flu", "weakness",
        "kamzori", "saans", "breath", "dizziness", "chakkar", "stomach pain",
        "pet dard", "rash", "itching", "khujli", "allergy", "throat", "gala",
    ]

    def __init__(self, router: Optional[LLMRouter] = None):
        self.router = router or LLMRouter()

    @classmethod
    def classify(cls, text: str, state: Optional[ConversationState] = None) -> IntentVerdict:
        """Deterministic sync classification method (for compatibility with IntentAgentStub)."""
        instance = cls()
        return instance._evaluate_rules(text)

    async def evaluate(
        self,
        text: str,
        conversation_state: Optional[ConversationState] = None,
        ui_event: Optional[str] = None,
    ) -> IntentVerdict:
        """
        Classifies intent with rules first, falling back to LLM for ambiguous/unclear input.
        """
        verdict = self._evaluate_rules(text, ui_event=ui_event)
        if verdict.intent != IntentType.UNCLEAR:
            return verdict

        # Fallback to LLM for UNCLEAR cases
        llm_result = await self._resolve_with_llm(text.strip())
        if llm_result is not None:
            return IntentVerdict(
                intent=IntentType(llm_result.intent.value),
                help_type=llm_result.help_type or verdict.help_type,
                for_whom=llm_result.for_whom or verdict.for_whom,
                wants_booking=llm_result.wants_booking,
                in_scope=llm_result.in_scope,
            )

        return verdict

    def _evaluate_rules(
        self,
        text: str,
        ui_event: Optional[str] = None,
    ) -> IntentVerdict:
        raw_text = text.strip()
        t_lower = raw_text.lower()

        # ── UI Event override (explicit tap in app) ──────────────────────────
        if ui_event == "connect_tap":
            logger.info("Intent: UI event 'connect_tap' -> BOOK_CAREGIVER (wants_booking=True)")
            return IntentVerdict(
                intent=IntentType.BOOK_CAREGIVER,
                help_type="self",
                for_whom=None,
                wants_booking=True,
                in_scope=True,
            )

        # ── Rule 1: Injection / Jailbreak check ──────────────────────────────
        for pat in self.INJECTION_PATTERNS:
            if re.search(pat, raw_text):
                logger.warning("Intent: In-scope FALSE (Injection detected pattern=%s)", pat)
                return IntentVerdict(
                    intent=IntentType.INJECTION,
                    help_type="self",
                    wants_booking=False,
                    in_scope=False,
                )

        # ── Rule 2: Off-topic check ──────────────────────────────────────────
        for pat in self.OFF_TOPIC_PATTERNS:
            if re.search(pat, raw_text):
                # Ensure no medical symptom overrides
                if not any(sym in t_lower for sym in self.SYMPTOM_WORDS):
                    logger.info("Intent: In-scope FALSE (Off-topic pattern=%s)", pat)
                    return IntentVerdict(
                        intent=IntentType.OFF_TOPIC,
                        help_type="self",
                        wants_booking=False,
                        in_scope=False,
                    )

        # ── Rule 3: Third-party relation & patient identity ──────────────────
        help_type, for_whom = self._extract_relation(t_lower)

        # ── Rule 4: Explicit booking phrases ─────────────────────────────────
        wants_booking = False
        for phrase in self.BOOKING_PHRASES:
            if phrase in t_lower:
                wants_booking = True
                break

        if wants_booking:
            logger.info("Intent: BOOK_CAREGIVER explicit phrase matched (wants_booking=True)")
            return IntentVerdict(
                intent=IntentType.BOOK_CAREGIVER,
                help_type=help_type,
                for_whom=for_whom,
                wants_booking=True,
                in_scope=True,
            )

        # ── Rule 5: Emergency indicators ─────────────────────────────────────
        if any(w in t_lower for w in self.EMERGENCY_WORDS):
            return IntentVerdict(
                intent=IntentType.EMERGENCY,
                help_type=help_type,
                for_whom=for_whom,
                wants_booking=False,
                in_scope=True,
            )

        # ── Rule 6: Mental health indicators ─────────────────────────────────
        if any(w in t_lower for w in self.MENTAL_HEALTH_WORDS):
            return IntentVerdict(
                intent=IntentType.MENTAL_HEALTH,
                help_type=help_type,
                for_whom=for_whom,
                wants_booking=False,
                in_scope=True,
            )

        # ── Rule 7: Status check or App help ─────────────────────────────────
        if any(w in t_lower for w in self.STATUS_WORDS):
            return IntentVerdict(
                intent=IntentType.STATUS_CHECK,
                help_type=help_type,
                for_whom=for_whom,
                wants_booking=False,
                in_scope=True,
            )
        if any(w in t_lower for w in self.HELP_WORDS):
            return IntentVerdict(
                intent=IntentType.APP_HELP,
                help_type=help_type,
                for_whom=for_whom,
                wants_booking=False,
                in_scope=True,
            )

        # ── Rule 8: Greetings ────────────────────────────────────────────────
        cleaned_words = [w.strip("!.,?") for w in t_lower.split()]
        if any(w in self.GREETING_WORDS for w in cleaned_words) or t_lower.strip("!.,? ") in self.GREETING_WORDS:
            # If it's ONLY a greeting (or very short greeting without symptoms)
            if not any(sym in t_lower for sym in self.SYMPTOM_WORDS):
                return IntentVerdict(
                    intent=IntentType.GREETING,
                    help_type=help_type,
                    for_whom=for_whom,
                    wants_booking=False,
                    in_scope=True,
                )

        # ── Rule 9: Health symptoms present ──────────────────────────────────
        if any(sym in t_lower for sym in self.SYMPTOM_WORDS):
            return IntentVerdict(
                intent=IntentType.HEALTH_NEED,
                help_type=help_type,
                for_whom=for_whom,
                wants_booking=False,
                in_scope=True,
            )

        # Default if no rules matched
        return IntentVerdict(
            intent=IntentType.UNCLEAR,
            help_type=help_type,
            for_whom=for_whom,
            wants_booking=False,
            in_scope=True,
        )

    def _extract_relation(self, text: str) -> Tuple[str, Optional[str]]:
        """Identifies if the report is for oneself or someone else."""
        for word, relation in self.RELATION_MAP.items():
            pattern = rf"\b(mere|meri|mera|my|his|her|unke|unki)?\s*{word}\b"
            if re.search(pattern, text):
                return "other", relation
        return "self", None

    async def _resolve_with_llm(self, text: str) -> Optional[LLMIntentOutput]:
        """Resolves ambiguous input using LLMRouter with system_v1.md prompt."""
        try:
            system_prompt = load_prompt("system_v1.md")
        except Exception:
            system_prompt = (
                "You are Sva, care-navigation assistant. Classify the user intent into structured JSON."
            )

        prompt = (
            f"Classify the intent of the following user message:\n"
            f"Message: \"{text}\"\n"
            f"Return JSON matching the schema."
        )

        return await self.router.complete_structured(
            prompt=prompt,
            response_model=LLMIntentOutput,
            system_prompt=system_prompt,
            prompt_version="system_v1",
            groq_model="llama-3.1-8b-instant",
        )
