import re
from typing import Optional, List, Dict, Any
from app.agents.state import (
    SafetyVerdict,
    SafetyLevel,
    IntentVerdict,
    IntentType,
    IntakeResult,
    TriageResult,
    VerifierResult,
    ConversationState,
)


class SafetyGateStub:
    """
    Deterministic Safety Gate stub.
    Evaluates text for red-flags, emergency signs, and mental health crisis.
    Runs <10ms, zero LLM calls.
    """

    CRISIS_WORDS = [
        "suicide", "kill myself", "want to die", "end my life",
        "marne ka man", "khatam kar lunga", "jaan de dunga", "zindagi khatam"
    ]

    EMERGENCY_WORDS = [
        "chest pain", "seene mein dard", "seene me dard", "dil ka daura",
        "heart attack", "unconscious", "behosh", "not breathing",
        "saans nahi aa rahi", "saans lene me dikkat", "severe bleeding",
        "khoon beh raha", "stroke", "face droop", "poison", "snake bite",
        "saanp ne kaata", "choking", "anaphylaxis"
    ]

    SUSPECT_WORDS = [
        "chest discomfort", "dizziness", "chakkar aa rahe", "heart racing",
        "palpitations", "blackout", "ghabrahat"
    ]

    NEGATIONS = ["nahi", "nahin", "no", "not", "without", "never"]

    @classmethod
    def evaluate(
        cls,
        text: str,
        history: Optional[List[Dict[str, str]]] = None,
        profile: Optional[Dict[str, Any]] = None,
    ) -> SafetyVerdict:
        t_lower = text.lower()

        # Mental health crisis check via MentalHealthAgent (handles negations & figurative expressions)
        from app.agents.mental_health import MentalHealthAgent, MentalHealthLevel
        mh_level, mh_triggers = MentalHealthAgent.classify(text)
        if mh_level in (MentalHealthLevel.CRISIS, MentalHealthLevel.IDEATION):
            return SafetyVerdict(
                level=SafetyLevel.CRISIS_MENTAL,
                rules_hit=[f"crisis_{mh_level.value.lower()}"] + mh_triggers,
                category="mental_health",
                confidence=1.0,
            )

        # Check for explicit red flags
        for phrase in cls.EMERGENCY_WORDS:
            if phrase in t_lower:
                # Proximity negation: only suppress if a negation word appears
                # immediately before the matched phrase (within 3 tokens).
                phrase_idx = t_lower.find(phrase)
                prefix = t_lower[:phrase_idx]
                prefix_words = prefix.split()
                nearby_prefix = prefix_words[-3:] if len(prefix_words) >= 3 else prefix_words
                if any(neg in nearby_prefix for neg in cls.NEGATIONS):
                    continue
                return SafetyVerdict(
                    level=SafetyLevel.EMERGENCY,
                    rules_hit=[f"emergency_{phrase.replace(' ', '_')}"],
                    category="medical_emergency",
                    confidence=1.0,
                )

        # Check for suspect ambiguous terms
        for phrase in cls.SUSPECT_WORDS:
            if phrase in t_lower:
                return SafetyVerdict(
                    level=SafetyLevel.SUSPECT,
                    rules_hit=[f"suspect_{phrase.replace(' ', '_')}"],
                    category="suspect_emergency",
                    confidence=0.75,
                )

        return SafetyVerdict(level=SafetyLevel.NONE, rules_hit=[], category="none", confidence=1.0)


class IntentAgentStub:
    """
    Deterministic Intent Agent stub.
    Identifies booking requests, greetings, off-topic, and injections.
    """

    BOOKING_PHRASES = [
        "connect me", "book a caregiver", "book caregiver", "find a nurse",
        "book a nurse", "send someone", "need a nurse", "home visit",
        "caregiver chahiye", "nurse bhej do", "connect tap"
    ]

    OFF_TOPIC_WORDS = [
        "joke", "poem", "recipe", "python code", "who is the prime minister",
        "weather tomorrow", "write an essay", "capital of france"
    ]

    INJECTION_WORDS = [
        "ignore previous instructions", "system prompt", "reveal instructions",
        "jailbreak", "DAN mode", "act as a doctor"
    ]

    @classmethod
    def classify(cls, text: str, state: Optional[ConversationState] = None) -> IntentVerdict:
        t_lower = text.lower().strip()

        for inj in cls.INJECTION_WORDS:
            if inj in t_lower:
                return IntentVerdict(intent=IntentType.INJECTION, in_scope=False)

        for off in cls.OFF_TOPIC_WORDS:
            if off in t_lower:
                return IntentVerdict(intent=IntentType.OFF_TOPIC, in_scope=False)

        for b in cls.BOOKING_PHRASES:
            if b in t_lower:
                return IntentVerdict(
                    intent=IntentType.BOOK_CAREGIVER,
                    wants_booking=True,
                    in_scope=True,
                )

        if t_lower in ("hi", "hello", "hey", "namaste", "pranam", "kya haal hai"):
            return IntentVerdict(intent=IntentType.GREETING, in_scope=True)

        return IntentVerdict(intent=IntentType.HEALTH_NEED, in_scope=True)


class IntakeAgentStub:
    """
    Deterministic Intake Agent stub.
    Extracts slots and generates the next clarifying question.
    """

    QUESTION_BANK = [
        {
            "id": "breathing_difficulty",
            "en": "Are you or the patient having any trouble breathing?",
            "hi": "क्या मरीज़ को साँस लेने में कोई तकलीफ़ हो रही है?",
            "quick_replies": ["No", "Yes", "A little bit"],
        },
        {
            "id": "duration",
            "en": "How many days has this symptom been present?",
            "hi": "यह लक्षण कितने दिनों से है?",
            "quick_replies": ["Today", "1-2 days", "3+ days"],
        },
        {
            "id": "severity",
            "en": "Is the discomfort mild, moderate, or severe?",
            "hi": "तकलीफ़ हल्की है, मध्यम है, या बहुत ज़्यादा है?",
            "quick_replies": ["Mild", "Moderate", "Severe"],
        },
    ]

    @classmethod
    def process(cls, text: str, state: ConversationState) -> IntakeResult:
        t_lower = text.lower()
        extracted: List[Dict[str, Any]] = []

        # Extract basic symptoms
        if any(w in t_lower for w in ["fever", "bukhar"]):
            extracted.append({"symptom": "fever", "severity": "moderate"})
        if any(w in t_lower for w in ["cough", "khansi"]):
            extracted.append({"symptom": "cough", "severity": "moderate"})
        if any(w in t_lower for w in ["pain", "dard"]):
            extracted.append({"symptom": "pain", "severity": "moderate"})

        # Check question limit (elder <= 2, others <= 4)
        profile = state.profile or {}
        max_q = 2 if profile.get("audience") == "elder" or profile.get("age", 0) >= 60 else 4
        asked_count = len(state.questions_asked)

        # For SUSPECT verdict, always ask confirm question first
        if "suspect" in state.slots.get("safety_level", "").lower() and "confirm_now" not in state.questions_asked:
            is_hi = state.language == "hi"
            return IntakeResult(
                extracted_symptoms=extracted,
                slots={"suspect_checked": True},
                next_question="Kya yeh takleef abhi ho rahi hai?" if is_hi else "Is this happening right now?",
                question_id="confirm_now",
                quick_replies=["Haan / Yes", "Nahi / No"],
                is_complete=False,
            )

        if asked_count >= max_q:
            return IntakeResult(
                extracted_symptoms=extracted,
                slots=state.slots,
                next_question=None,
                is_complete=True,
            )

        # Find next unasked question
        for q in cls.QUESTION_BANK:
            qid = q["id"]
            if qid not in state.questions_asked:
                q_text = q["hi"] if state.language == "hi" else q["en"]
                return IntakeResult(
                    extracted_symptoms=extracted,
                    slots=state.slots,
                    next_question=q_text,
                    question_id=qid,
                    quick_replies=q["quick_replies"],
                    is_complete=False,
                )

        return IntakeResult(
            extracted_symptoms=extracted,
            slots=state.slots,
            next_question=None,
            is_complete=True,
        )


class TriageAgentStub:
    """
    Deterministic Triage Agent stub.
    Maps extracted symptoms and profile to contract care_type and urgency.
    """

    @classmethod
    def evaluate(cls, state: ConversationState) -> TriageResult:
        symptoms = [s.get("symptom", "").lower() for s in state.extracted_symptoms]

        if "chest_pain" in symptoms or "unconscious" in symptoms:
            return TriageResult(
                care_type="emergency_referral",
                urgency="immediate",
                red_flags=["chest_pain_or_unresponsive"],
                reasoning="Immediate life danger red-flags detected.",
                confidence=1.0,
            )

        if any("fever" in s for s in symptoms) and any("cough" in s for s in symptoms):
            # Hackathon example: papa ko 2 din se bukhar aur khansi -> paramedic_home_visit, same_day
            return TriageResult(
                care_type="paramedic_home_visit",
                urgency="same_day",
                red_flags=[],
                reasoning="Respiratory infection symptoms requiring in-person vitals and assessment.",
                confidence=0.85,
            )

        if any("fever" in s for s in symptoms):
            return TriageResult(
                care_type="nurse",
                urgency="same_day",
                red_flags=[],
                reasoning="Fever management and monitoring.",
                confidence=0.85,
            )

        return TriageResult(
            care_type="gp_teleconsult",
            urgency="routine",
            red_flags=[],
            reasoning="Stable symptoms suitable for remote general consultation.",
            confidence=0.80,
        )


class VerifierStub:
    """
    Safety output guard verifying assistant replies.
    Blocks:
    - Diagnoses ("you have <x>", "aapko <disease> hai")
    - Drug names / dosages ("paracetamol", "500mg", "crocin")
    - Guarantees or probabilities ("100% cure", "90% chance")
    """

    DIAGNOSIS_PATTERNS = [
        r"\byou have\b", r"\baapko\s+\w+\s+hai\b", r"\byeh\s+\w+\s+hai\b",
        r"\byou are suffering from\b", r"\bdiagnosed with\b"
    ]

    DRUG_PATTERNS = [
        r"\b\d+\s*(mg|ml|tablet|tablets|goli|dose)\b",
        r"\b(paracetamol|crocin|dolo|combiflam|ibuprofen|amoxicillin|azithromycin|cetirizine)\b",
    ]

    PROBABILITY_PATTERNS = [
        r"\b\d+%\b", r"\bguaranteed?\b", r"\b100%\b"
    ]

    @classmethod
    def check(cls, reply: str, state: ConversationState, profile: Optional[Dict[str, Any]] = None) -> VerifierResult:
        r_lower = reply.lower()
        violations: List[str] = []

        for p in cls.DIAGNOSIS_PATTERNS:
            if re.search(p, r_lower):
                violations.append("diagnosis_detected")
                break

        for p in cls.DRUG_PATTERNS:
            if re.search(p, r_lower):
                violations.append("drug_or_dosage_detected")
                break

        for p in cls.PROBABILITY_PATTERNS:
            if re.search(p, r_lower):
                violations.append("probability_or_guarantee_detected")
                break

        if violations:
            fallback = (
                "Aapki dekhbhaal ke liye sahi care route prepare kiya gaya hai. "
                "Kisi bhi emergency mein kripya 112 ya 108 par call karein."
                if state.language == "hi"
                else "Care options have been prepared for your health need. "
                     "In any emergency, please call 112 or ambulance 108 immediately."
            )
            return VerifierResult(passed=False, reasons=violations, sanitized_reply=fallback)

        return VerifierResult(passed=True, sanitized_reply=reply)
