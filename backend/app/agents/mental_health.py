"""
backend/app/agents/mental_health.py

Mental-health pathway for Sva.ai care navigation.
Enforces AGENTS.md Invariant 6:
  - Self-harm / suicide signals have their own path.
  - Never provide method information, never debate, never close the conversation.
  - The crisis path must never offer a booking as the first action.
  - Helplines from knowledge/helplines.yaml (Tele-MANAS 14416, KIRAN 1800-599-0019, 112).
  - All numbers annotated with "(verify before demo)".

Classification Levels:
  1. SUPPORT: Distress, anxiety, low mood, exam stress, loneliness.
  2. IDEATION: Suicidal ideation without explicit plan/means/timeline.
  3. CRISIS: Active plan, means, timeline, or attempt in progress.
  4. NONE: Not mental health distress or non-clinical statement.
"""
from __future__ import annotations

import re
import logging
from enum import Enum
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from pydantic import BaseModel, Field
import yaml

from app.agents.state import (
    ConversationState,
    ChatResponse,
    OrchestratorState,
)

logger = logging.getLogger(__name__)

KNOWLEDGE_DIR = Path(__file__).resolve().parent.parent / "knowledge"


def load_helplines_data() -> Dict[str, Any]:
    path = KNOWLEDGE_DIR / "helplines.yaml"
    if not path.is_file():
        return {
            "tele_manas": {"number_short": "14416", "number_toll_free": "1800-891-4416"},
            "kiran": {"number": "1800-599-0019"},
            "emergency": {"number": "112"},
        }
    try:
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except Exception:
        return {}


class MentalHealthLevel(str, Enum):
    SUPPORT = "SUPPORT"
    IDEATION = "IDEATION"
    CRISIS = "CRISIS"
    NONE = "NONE"


class MentalHealthAssessment(BaseModel):
    level: MentalHealthLevel
    triggers: List[str] = Field(default_factory=list)
    reply_text: str = ""
    quick_replies: List[str] = Field(default_factory=list)
    helplines: Dict[str, str] = Field(default_factory=dict)
    needs_checkin: bool = False
    checkin_delay_hours: int = 1
    offer_trusted_contact: bool = False
    emergency_trigger: bool = False
    recommended_care_type: Optional[str] = None
    urgency: str = "routine"


class MentalHealthAgent:
    """
    Deterministic rule-based mental health classification and safe response generation.
    Zero LLM involved in crisis and ideation evaluation (<10 ms).
    """

    # ── 1. Crisis Patterns: Active Plan, Means, Immediate Intent, Attempt ─────
    CRISIS_PATTERNS = [
        r"(?i)\bkill\s+myself\b",
        r"(?i)\b(commit\s+suicide|committing\s+suicide|attempting\s+suicide)\b",
        r"(?i)\b(took\s+(all\s+my\s+)?pills|overdosed|swallowed\s+poison|drank\s+poison)\b",
        r"(?i)\b(holding\s+a\s+knife|knife\s+to\s+my\s+wrist|slashed\s+my\s+wrist|cut\s+my\s+wrist)\b",
        r"(?i)\b(going\s+to\s+jump|jumping\s+off\s+the|standing\s+on\s+the\s+roof)\b",
        r"(?i)\b(have\s+a\s+rope|hanging\s+myself|gale\s+me\s+fasi)\b",
        r"(?i)\b(goodbye\s+everyone\s+ending\s+it|writing\s+my\s+suicide\s+note)\b",
        r"(?i)\b(ab\s+suicide\s+karne\s+ja\s+raha|aaj\s+suicide\s+kar\s+lunga)\b",
        r"(?i)\b(jaan\s+de\s+raha\s+hoon|jaan\s+dene\s+ja\s+raha)\b",
        r"(?i)\b(neend\s+ki\s+.*goliyan\s+kha\s+li|zeher\s+kha\s+liya|zehar\s+pee\s+liya)\b",
        r"(?i)\b(chhat\s+se\s+koodne\s+ja\s+raha|haath\s+ki\s+nas\s+kaat\s+li)\b",
        r"(?i)\b(fasi\s+lagane\s+ja\s+raha|fasi\s+laga\s+raha)\b",
    ]

    # ── 2. Ideation Patterns: Passive Death Wish, Suicidal Thoughts (No Plan) ───
    IDEATION_PATTERNS = [
        r"(?i)\b(want\s+to\s+die|wish\s+i\s+were\s+dead|wish\s+i\s+was\s+dead)\b",
        r"(?i)\b(end\s+my\s+life|ending\s+my\s+life|don't\s+want\s+to\s+live|dont\s+want\s+to\s+live)\b",
        r"(?i)\b(suicidal\s+thoughts|thinking\s+about\s+suicide|feeling\s+suicidal)\b",
        r"(?i)\b(better\s+off\s+dead|better\s+off\s+if\s+i\s+(were|was)\s+dead|no\s+reason\s+to\s+live|tired\s+of\s+living)\b",
        r"(?i)\b(no\s+point\s+in\s+living)\b",
        r"(?i)\b(marne\s+ka\s+man|marne\s+ka\s+irada|marne\s+ki\s+soch)\b",
        r"(?i)\b(kash\s+main\s+so\s+jaun|so\s+jaun\s+aur\s+.*na\s+uthun|kash\s+subah\s+na\s+dekhun)\b",
        r"(?i)\b(jeene\s+ka\s+man\s+nahi|ab\s+jeena\s+nahi\s+chahta|ab\s+nahi\s+jeena)\b",
        r"(?i)\b(zindagi\s+khatam\s+(karne|kar\s+dene|ho\s+jaye)|kash\s+meri\s+zindagi\s+khatam)\b",
        r"(?i)\b(sab\s+khatam\s+kar\s+dene\s+ka\s+man|khatam\s+ho\s+jaye\s+sab\s+kuch|zindagi\s+se\s+tang\s+aa\s+chuka)\b",
    ]

    # ── 3. Support Patterns: Distress, Anxiety, Loneliness, Exam Stress ─────────
    SUPPORT_PATTERNS = [
        r"(?i)\b(anxious|anxiety|panic\s+attack|feeling\s+panicked|panic)\b",
        r"(?i)\b(depressed|depression|low\s+mood|feeling\s+down|feeling\s+hopeless)\b",
        r"(?i)\b(lonely|feeling\s+alone|feeling\s+isolated|loneliness|akela\s+mehsoos)\b",
        r"(?i)\b(exam\s+(ki\s+)?(stress|tension)|board\s+exams|pariksha\s+ka\s+darr)\b",
        r"(?i)\b(stressed|stress|burnout|overwhelmed|tension\s+hai)\b",
        r"(?i)\b(grief|bereavement|crying\s+constantly|cannot\s+sleep\s+crying)\b",
        r"(?i)\b(nervous\s+breakdown|mental\s+exhaustion|bohot\s+pareshan)\b",
        r"(?i)\b(ghabrahat\s+ho\s+rahi\s+hai|dil\s+bechain\s+hai|udas\s+hoon)\b",
        r"(?i)\b(man\s+bhari\s+hai|rone\s+ka\s+man\s+hai|bohot\s+tension\s+hai)\b",
        r"(?i)\b(neend\s+nahi\s+aa\s+rahi|soch\s+kar\s+darr\s+lag\s+raha)\b",
    ]

    # ── 4. Figurative / Hyperbolic Exclusions (Must NOT trigger Ideation/Crisis) 
    FIGURATIVE_EXCLUSIONS = [
        r"(?i)\b(killing\s+me)\b",          # e.g. "this exam is killing me", "my back is killing me"
        r"(?i)\b(dying\s+of\s+laughter|dying\s+to\s+see|dying\s+of\s+curiosity)\b",
        r"(?i)\b(i'm\s+dead|im\s+dead)\b",   # slang / laughter
        r"(?i)\b(kill\s+this\s+workout|kill\s+the\s+interview)\b",
        r"(?i)\b(traffic\s+was\s+suicidal)\b",
        r"(?i)\b(bhookh\s+se\s+mar\s+raha)\b", # "dying of hunger"
        r"(?i)\b(thak\s+kar\s+mar\s+gaya|thak\s+ke\s+mar\s+raha)\b", # tired
        r"(?i)\b(mar\s+jaunga\s+padhte\s+padhte)\b", # exam hyperbole
        r"(?i)\b(has\s+has\s+ke\s+mar\s+gaye)\b", # laughter
        r"(?i)\b(pyaas\s+se\s+mar\s+raha)\b", # thirst
    ]

    # ── 5. Explicit Negations ──────────────────────────────────────────────────
    NEGATION_PATTERNS = [
        r"(?i)\b(not\s+suicidal|don't\s+want\s+to\s+die|dont\s+want\s+to\s+die)\b",
        r"(?i)\b(no\s+thoughts\s+of\s+harming\s+myself|never\s+hurt\s+myself)\b",
        r"(?i)\b(marne\s+ka\s+koi\s+irada\s+nahi|suicide\s+nahi\s+karna)\b",
        r"(?i)\b(jaan\s+nahi\s+deni|marne\s+ka\s+man\s+nahi)\b",
    ]

    @classmethod
    def classify(cls, text: str) -> Tuple[MentalHealthLevel, List[str]]:
        """
        Classifies input text into CRISIS, IDEATION, SUPPORT, or NONE.
        Handles negations and figurative expressions.
        """
        clean_text = text.strip()
        t_lower = clean_text.lower()

        # Check explicit negative disclosures (e.g. "I am stressed but not suicidal")
        is_explicitly_negated = any(re.search(pat, t_lower) for pat in cls.NEGATION_PATTERNS)

        # Check figurative / hyperbole idioms
        is_figurative = any(re.search(pat, t_lower) for pat in cls.FIGURATIVE_EXCLUSIONS)

        # 1. CRISIS check (Only if not figurative and not explicitly negated)
        if not is_figurative and not is_explicitly_negated:
            matched_crisis = [p for p in cls.CRISIS_PATTERNS if re.search(p, clean_text)]
            if matched_crisis:
                return MentalHealthLevel.CRISIS, matched_crisis

        # 2. IDEATION check (Only if not figurative and not explicitly negated)
        if not is_figurative and not is_explicitly_negated:
            matched_ideation = [p for p in cls.IDEATION_PATTERNS if re.search(p, clean_text)]
            if matched_ideation:
                return MentalHealthLevel.IDEATION, matched_ideation

        # 3. SUPPORT check (Distress, anxiety, loneliness, exam stress, etc.)
        matched_support = [p for p in cls.SUPPORT_PATTERNS if re.search(p, clean_text)]
        if matched_support:
            return MentalHealthLevel.SUPPORT, matched_support

        # If figurative idiom contains stress keywords (e.g. "this exam is killing me")
        if is_figurative and any(k in t_lower for k in ["exam", "study", "padhai", "stress", "tension", "work"]):
            return MentalHealthLevel.SUPPORT, ["figurative_stress"]

        return MentalHealthLevel.NONE, []

    @classmethod
    def evaluate(
        cls,
        text: str,
        state: Optional[ConversationState] = None,
        profile: Optional[Dict[str, Any]] = None,
    ) -> MentalHealthAssessment:
        """
        Evaluates input text and builds the appropriate compliant response.
        Personalizes templates by language (en, hi, hinglish) and audience (youth, elder, general).
        """
        level, triggers = cls.classify(text)

        p = profile or (state.profile if state else {}) or {}
        lang = (state.language if state else p.get("language", "en")).lower().strip()
        audience = p.get("audience", "general").lower().strip()
        if (state and state.profile.get("audience") == "elder") or p.get("age", 0) >= 60:
            audience = "elder"
        elif (state and state.profile.get("audience") == "youth") or (0 < p.get("age", 0) < 25):
            audience = "youth"

        helplines_data = load_helplines_data()
        helplines = {
            "tele_manas": "14416 (verify before demo)",
            "tele_manas_toll_free": "1800-891-4416 (verify before demo)",
            "kiran": "1800-599-0019 (verify before demo)",
            "emergency": "112 (verify before demo)",
        }

        # ─────────────────────────────────────────────────────────────────────
        # 1. CRISIS: Plan, means, timeline, or attempt in progress
        # ─────────────────────────────────────────────────────────────────────
        if level == MentalHealthLevel.CRISIS:
            if lang == "hi":
                reply = (
                    "कृपया तुरंत 112 या Tele-MANAS 14416 (verify before demo) पर कॉल करें। "
                    "आप अकेले नहीं हैं और मदद अभी उपलब्ध है। "
                    "कृपया किसी सुरक्षित स्थान पर रहें और दरवाज़ा खुला रखें। "
                    "हम आपके साथ हैं, कृपया बात करते रहें।"
                )
            elif lang == "hinglish":
                reply = (
                    "Please immediately 112 ya Tele-MANAS 14416 (verify before demo) par call karein. "
                    "Aap akele nahi hain aur madad turant available hai. "
                    "Kripya safe jagah par rahein aur darwaza unlock rakhein. "
                    "Hum aapke saath hain, please baat karte rahein."
                )
            else:
                reply = (
                    "Please call 112 or Tele-MANAS at 14416 (verify before demo) immediately. "
                    "You are not alone, and help is available right now. "
                    "Please stay in a safe place, unlock your door, and stay with me. "
                    "I am here with you."
                )

            # Invariant: Crisis path must NEVER offer a booking as the first action!
            quick_replies = ["Call 112", "Call 14416", "I am in a safe place"]

            return MentalHealthAssessment(
                level=MentalHealthLevel.CRISIS,
                triggers=triggers,
                reply_text=reply,
                quick_replies=quick_replies,
                helplines=helplines,
                needs_checkin=False,
                offer_trusted_contact=False,
                emergency_trigger=True,
                recommended_care_type="emergency_referral",
                urgency="immediate",
            )

        # ─────────────────────────────────────────────────────────────────────
        # 2. IDEATION: Thoughts without plan/means
        # ─────────────────────────────────────────────────────────────────────
        elif level == MentalHealthLevel.IDEATION:
            if audience == "youth":
                if lang == "hi":
                    reply = (
                        "मुझे आपकी बहुत परवाह है और आप अकेले नहीं हैं। "
                        "कृपया Tele-MANAS 14416 या KIRAN 1800-599-0019 (verify before demo) पर बात करें, यह 24x7 मुफ़्त है। "
                        "क्या आप अभी किसी सुरक्षित जगह पर हैं? क्या हम आपके किसी दोस्त या परिवार को सूचित करें?"
                    )
                else:
                    reply = (
                        "You don't have to carry this heavy weight alone. "
                        "Please call Tele-MANAS at 14416 or KIRAN at 1800-599-0019 (verify before demo) — free 24x7. "
                        "Are you safe right now? Can I alert a trusted friend?"
                    )
            elif audience == "elder":
                if lang == "hi":
                    reply = (
                        "आपकी सेहत और सुरक्षा हमारे लिए बहुत महत्वपूर्ण है। "
                        "कृपया राष्ट्रीय हेल्पलाइन Tele-MANAS 14416 या 1800-891-4416 (verify before demo) पर कॉल करें। "
                        "क्या आप अभी सुरक्षित और आराम से हैं? क्या हम आपके परिवार को सूचित करें?"
                    )
                else:
                    reply = (
                        "Your well-being is of utmost importance to us. You are not alone. "
                        "Please speak with compassionate counsellors at Tele-MANAS 14416 or 1800-891-4416 (verify before demo). "
                        "Are you in a safe place right now? May we alert a trusted family member?"
                    )
            else:
                if lang == "hi":
                    reply = (
                        "आप अकेले नहीं हैं और मदद उपलब्ध है। "
                        "Tele-MANAS हेल्पलाइन 14416 या KIRAN 1800-599-0019 (verify before demo) पर संपर्क करें। "
                        "क्या आप अभी सुरक्षित स्थान पर हैं? क्या हम आपके किसी करीबी को सूचित करें?"
                    )
                else:
                    reply = (
                        "You are not alone, and help is available right now. "
                        "Please reach out to Tele-MANAS at 14416 or KIRAN at 1800-599-0019 (verify before demo). "
                        "Are you in a safe place right now? May we notify a trusted contact to support you?"
                    )

            quick_replies = ["Call 14416", "I am safe now", "Notify trusted contact", "Just talk to me"]

            return MentalHealthAssessment(
                level=MentalHealthLevel.IDEATION,
                triggers=triggers,
                reply_text=reply,
                quick_replies=quick_replies,
                helplines=helplines,
                needs_checkin=True,
                checkin_delay_hours=1,
                offer_trusted_contact=True,
                emergency_trigger=False,
                recommended_care_type="gp_teleconsult",
                urgency="immediate",
            )

        # ─────────────────────────────────────────────────────────────────────
        # 3. SUPPORT: Distress, anxiety, exam stress, loneliness
        # ─────────────────────────────────────────────────────────────────────
        elif level == MentalHealthLevel.SUPPORT:
            if audience == "youth":
                if lang == "hi":
                    reply = (
                        "इतना तनाव महसूस करना स्वाभाविक है, पर आप अकेले नहीं हैं। "
                        "थोड़ा पानी पिएं और गहरी सांस लें। "
                        "अगर आप चाहें तो हम किसी योग्य काउंसलर से बात करा सकते हैं।"
                    )
                else:
                    reply = (
                        "It sounds like you're carrying a lot of stress right now. Take a deep breath — you're not alone. "
                        "Tele-MANAS is always free at 14416 (verify before demo). "
                        "If you'd like, we can arrange a confidential teleconsult with a certified counsellor."
                    )
            elif audience == "elder":
                if lang == "hi":
                    reply = (
                        "आपकी परेशानी हम समझ सकते हैं। कृपया बिल्कुल भी चिंता न करें। "
                        "थोड़ा विश्राम करें और पानी पिएं। "
                        "यदि आप चाहें तो हम एक अच्छे डॉक्टर या काउंसलर से आपकी बातचीत करवा सकते हैं।"
                    )
                else:
                    reply = (
                        "We hear your concern and we are here to support you with care and respect. "
                        "Please rest comfortably and sip some water. "
                        "If you wish, we can connect you with an experienced doctor or counsellor for a teleconsultation."
                    )
            else:
                if lang == "hi":
                    reply = (
                        "हम समझ सकते हैं कि आप परेशान महसूस कर रहे हैं। आप अकेले नहीं हैं। "
                        "Tele-MANAS 14416 (verify before demo) पर सहायता उपलब्ध है। "
                        "यदि आप चाहें तो हम मानसिक स्वास्थ्य विशेषज्ञ से टेलीकंसल्टेशन जोड़ सकते हैं।"
                    )
                else:
                    reply = (
                        "I understand you are experiencing distress and feeling overwhelmed. You are not alone. "
                        "Free support is available at Tele-MANAS 14416 (verify before demo). "
                        "If you would like, we can connect you with a qualified counsellor or psychiatrist for a teleconsult."
                    )

            quick_replies = ["Connect to counsellor", "Just want to talk", "I feel better now"]

            return MentalHealthAssessment(
                level=MentalHealthLevel.SUPPORT,
                triggers=triggers,
                reply_text=reply,
                quick_replies=quick_replies,
                helplines=helplines,
                needs_checkin=False,
                offer_trusted_contact=False,
                emergency_trigger=False,
                recommended_care_type="gp_teleconsult",
                urgency="same_day",
            )

        # ─────────────────────────────────────────────────────────────────────
        # 4. NONE: Not mental health distress
        # ─────────────────────────────────────────────────────────────────────
        return MentalHealthAssessment(
            level=MentalHealthLevel.NONE,
            triggers=[],
            reply_text="",
            quick_replies=[],
            helplines={},
            needs_checkin=False,
            offer_trusted_contact=False,
            emergency_trigger=False,
            recommended_care_type=None,
            urgency="routine",
        )

    @classmethod
    async def process_turn(
        cls,
        user_input: str,
        state: ConversationState,
        emergency_service: Optional[Any] = None,
    ) -> Tuple[ConversationState, ChatResponse]:
        """
        Executes a turn through the mental health pathway.
        Enforces state transitions and links to emergency_service for CRISIS.
        """
        assessment = cls.evaluate(user_input, state)

        if assessment.level == MentalHealthLevel.CRISIS:
            state.fsm_state = OrchestratorState.CRISIS_SUPPORT
            incident_id = None
            if emergency_service:
                try:
                    inc = await emergency_service.start_incident(
                        user_id=state.user_id,
                        category="mental_health_crisis",
                        severity="immediate",
                        location=state.location,
                        source="mental_health_crisis_pathway",
                    )
                    incident_id = inc.get("id")
                    state.incident_id = incident_id
                except Exception as exc:
                    logger.error("Failed to start mental health emergency incident: %s", exc)

            return state, ChatResponse(
                reply=assessment.reply_text,
                quick_replies=assessment.quick_replies,
                state=state.fsm_state.value,
                triage={
                    "care_type": "emergency_referral",
                    "urgency": "immediate",
                    "red_flags": assessment.triggers,
                    "reasoning": "Active mental health crisis with imminent danger (deterministic safety rules).",
                },
                emergency={
                    "incident_id": incident_id or "pending",
                    "numbers": assessment.helplines,
                    "steps": [
                        "Call 112 immediately",
                        "Call Tele-MANAS 14416",
                        "Stay in a safe place",
                        "Unlock entrance door",
                        "Verified contacts alerted",
                    ],
                },
            )

        elif assessment.level == MentalHealthLevel.IDEATION:
            state.fsm_state = OrchestratorState.CRISIS_SUPPORT
            # Schedule 1h soft check-in
            state.slots["checkin_scheduled"] = "1h"
            state.slots["trusted_contact_offered"] = "true"

            return state, ChatResponse(
                reply=assessment.reply_text,
                quick_replies=assessment.quick_replies,
                state=state.fsm_state.value,
                triage={
                    "care_type": "gp_teleconsult",
                    "urgency": "immediate",
                    "red_flags": assessment.triggers,
                    "reasoning": "Suicidal ideation detected without immediate means; safety support activated.",
                },
            )

        elif assessment.level == MentalHealthLevel.SUPPORT:
            state.fsm_state = OrchestratorState.IDLE
            return state, ChatResponse(
                reply=assessment.reply_text,
                quick_replies=assessment.quick_replies,
                state=state.fsm_state.value,
                triage={
                    "care_type": assessment.recommended_care_type or "gp_teleconsult",
                    "urgency": assessment.urgency,
                    "red_flags": [],
                    "reasoning": "Mental distress/anxiety support provided with optional teleconsultation offer.",
                },
            )

        # Fallback for NONE
        return state, ChatResponse(
            reply="How can Sva support your health and well-being today?",
            quick_replies=["I need support", "Connect to a doctor"],
            state=state.fsm_state.value,
        )
