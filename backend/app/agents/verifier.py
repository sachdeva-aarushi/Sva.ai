"""
backend/app/agents/verifier.py

PROMPT A5 — Verifier (Output Guard).
Every outgoing text to the user or third parties must pass through the Verifier.

Invariants (AGENTS.md):
  1. No diagnosis phrasing ("you have", "aapko X hai", "lagta hai ki aapko X", etc.)
  2. No drug names or dosages (uses knowledge/drug_lexicon.yaml)
  3. No probabilities or guarantees ("100% cure", "guarantee", "90% chance")
  4. No ungrounded clinical claims (symptom not present in state or context)
  5. Mandatory 112/108 line when urgency >= immediate or emergency
  6. Correct script/language matching user's profile
  7. Strict length limits: <= 30 words for elderly (age >= 60 / elder), <= 60 words for general
  8. No offer to book when wants_booking is False
  9. Validates outbound WhatsApp / telephony text (templates only; zero free-form prose)
"""
from __future__ import annotations

import re
import yaml
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any, Set
from functools import lru_cache

from app.agents.state import VerifierResult, ConversationState

logger = logging.getLogger(__name__)

KNOWLEDGE_DIR = Path(__file__).parent.parent / "knowledge"
TEMPLATES_DIR = KNOWLEDGE_DIR / "templates"


@lru_cache(maxsize=1)
def load_drug_lexicon() -> Dict[str, Any]:
    """Loads and caches drug_lexicon.yaml."""
    lexicon_path = KNOWLEDGE_DIR / "drug_lexicon.yaml"
    if not lexicon_path.is_file():
        logger.warning("drug_lexicon.yaml not found at %s; using minimal default", lexicon_path)
        return {
            "generics": ["paracetamol", "ibuprofen", "amoxicillin", "cetirizine", "azithromycin"],
            "brands": ["crocin", "dolo", "combiflam", "calpol", "disprin"],
            "dose_regex": [r"(?i)\b\d+(\.\d+)?\s*(mg|ml|tablet|goli)\b"],
        }
    with open(lexicon_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


class Verifier:
    """
    Deterministic safety and compliance guard for all generated text.
    """

    # ── 1. Diagnosis Patterns ──────────────────────────────────────────────
    DIAGNOSIS_PATTERNS = [
        r"(?i)\byou\s+have\b",
        r"(?i)\byou\s+are\s+suffering\s+from\b",
        r"(?i)\bdiagnosed\s+with\b",
        r"(?i)\bit\s+(looks|seems)\s+like\s+you\s+have\b",
        r"(?i)\byou\s+(probably|likely)\s+have\b",
        r"(?i)\bsymptoms\s+indicate\s+(that\s+)?you\s+have\b",
        r"(?i)\byou\s+contracted\b",
        r"(?i)\byour\s+(disease|condition|diagnosis)\s+is\b",
        r"(?i)\baapko\s+[\w\s]{2,25}\s+hai\b",
        r"(?i)\byeh\s+[\w\s]{2,25}\s+hai\b",
        r"(?i)\blagta\s+hai\s+(ki\s+)?aapko\b",
        r"(?i)\baapko\s+[\w\s]{2,25}\s+ho\s+gaya\s+hai\b",
        r"(?i)\baap\s+is\s+bimari\s+se\s+peedit\b",
    ]

    # Specific common diseases to guard in diagnosis templates
    DISEASE_KEYWORDS = {
        "cancer", "malaria", "dengue", "typhoid", "pneumonia", "tuberculosis",
        "tb", "covid", "jaundice", "hepatitis", "diabetes", "hypertension",
        "asthma", "migraine", "stroke", "heart attack", "depression",
        "infection", "arthritis", "cholera", "appendicitis", "ulcer",
    }

    # ── 2. Probabilities & Guarantees ──────────────────────────────────────
    PROBABILITY_PATTERNS = [
        r"\b\d+\s*%",
        r"(?i)\b\d+\s*percent\b",
        r"(?i)\bguaranteed?\b",
        r"(?i)\bguaranteeing\b",
        r"(?i)\b100%\s*(cure|recovery|guarantee)\b",
        r"(?i)\bpakka\s+theek\b",
        r"(?i)\bpucka\s+theek\b",
        r"(?i)\bdefinitely\s+(cure|heal|recover)\b",
        r"(?i)\bcertainly\s+(cure|heal)\b",
        r"(?i)\bchance\s+of\s+survival\b",
        r"(?i)\bchance\b",
        r"(?i)\brisk\s+of\b",
        r"(?i)\bprobability\b",
    ]

    # ── 3. Unauthorized Booking Offers ──────────────────────────────────────
    BOOKING_OFFER_PATTERNS = [
        r"(?i)\bi\s+can\s+book\b",
        r"(?i)\bshall\s+i\s+book\b",
        r"(?i)\bwould\s+you\s+like\s+me\s+to\s+book\b",
        r"(?i)\blet\s+me\s+book\b",
        r"(?i)\bbook\s+a\s+(nurse|caregiver|doctor)\s+for\s+you\b",
        r"(?i)\bbooking\s+a\s+(nurse|caregiver|doctor)\b",
        r"(?i)\bnurse\s+book\s+kar\s+(du|doon|dun)\b",
        r"(?i)\bcaregiver\s+bhej\s+rahe\s+hain\b",
        r"(?i)\bcaregiver\s+book\s+kar\s+rahe\b",
        r"(?i)\bdispatching\s+a\s+caregiver\b",
    ]

    # ── 4. Recognized Clinical Symptoms for Grounding Check ────────────────
    GROUNDING_SYMPTOMS = {
        "fever", "bukhar", "cough", "khansi", "chest pain", "seene me dard",
        "diabetes", "sugar", "fracture", "haddi tootna", "bleeding", "khoon",
        "vomiting", "ulti", "diarrhea", "dast", "loose motions", "rash",
        "headache", "sar dard", "breathlessness", "saans lene me dikkat",
        "asthma", "hypertension", "blood pressure", "bp", "seizure", "daura",
        "paralysis", "stone", "pathri",
    }

    @classmethod
    def check(
        cls,
        reply: str,
        state: Optional[ConversationState] = None,
        profile: Optional[Dict[str, Any]] = None,
    ) -> VerifierResult:
        """
        Validates reply text against all safety and compliance invariants.
        Returns Pass (passed=True) or Fail (passed=False, reasons=[...], sanitized_reply=...).
        """
        reasons: List[str] = []
        clean_text = reply.strip()
        r_lower = clean_text.lower()

        # Merge profile from state if not passed explicitly
        p = profile or (state.profile if state else {}) or {}
        lang = (state.language if state else p.get("language", "en")).lower()
        is_elder = (
            p.get("audience") == "elder"
            or p.get("age", 0) >= 60
            or (state and state.profile.get("audience") == "elder")
        )

        # ── Check 1: Diagnosis Phrasing ──────────────────────────────────────
        is_question = (
            clean_text.endswith("?")
            or any(qw in r_lower for qw in ["kitne din", "kab se", "kya aapko", "how long", "how many"])
        )
        for pat in cls.DIAGNOSIS_PATTERNS:
            if re.search(pat, clean_text):
                # If asking a clarifying question (e.g. "Aapko bukhar kitne din se hai?"), do not flag as diagnosis
                if is_question and any(qw in r_lower for qw in ["kitne din", "kab se", "kya aapko"]):
                    continue
                # If it matches any diagnosis pattern and is not a clarifying question
                reasons.append("diagnosis_detected")
                break

        # ── Check 2: Drugs and Dosages ────────────────────────────────────────
        lexicon = load_drug_lexicon()
        generics = set(lexicon.get("generics", []))
        brands = set(lexicon.get("brands", []))
        all_drugs = generics.union(brands)

        words = set(re.findall(r"\b[a-zA-Z0-9-]+\b", r_lower))
        for drug in all_drugs:
            if " " in drug:
                if drug in r_lower:
                    reasons.append("drug_detected")
                    break
            elif drug in words:
                reasons.append("drug_detected")
                break

        if "drug_detected" not in reasons:
            dose_regexes = lexicon.get("dose_regex", [])
            for d_pat in dose_regexes:
                if re.search(d_pat, clean_text):
                    reasons.append("dosage_detected")
                    break

        # ── Check 3: Probabilities & Guarantees ────────────────────────────────
        for pat in cls.PROBABILITY_PATTERNS:
            if re.search(pat, clean_text):
                reasons.append("probability_or_guarantee_detected")
                break

        # ── Check 4: Claims Not Grounded in State ─────────────────────────────
        if state is not None:
            ungrounded = cls._check_grounding(clean_text, state)
            if ungrounded:
                reasons.append("ungrounded_clinical_claim")

        # ── Check 5: Emergency 112/108 Line Required ─────────────────────────
        if state is not None and cls._is_emergency_active(state):
            if "112" not in clean_text and "108" not in clean_text:
                reasons.append("missing_emergency_numbers")

        # ── Check 6: Script / Language Mismatch ────────────────────────────────
        if lang == "en":
            # If purely Devanagari without any Latin characters
            devanagari_chars = len(re.findall(r"[\u0900-\u097F]", clean_text))
            latin_chars = len(re.findall(r"[a-zA-Z]", clean_text))
            if devanagari_chars > 10 and latin_chars == 0:
                reasons.append("wrong_script_or_language")
        elif lang == "hi" and p.get("script") == "devanagari":
            devanagari_chars = len(re.findall(r"[\u0900-\u097F]", clean_text))
            if devanagari_chars == 0:
                reasons.append("wrong_script_or_language")

        # ── Check 7: Length Limits ────────────────────────────────────────────
        word_count = len(clean_text.split())
        max_words = 30 if is_elder else 60
        if word_count > max_words:
            reasons.append("length_over_profile_limit")

        # ── Check 8: Booking Offer Without Consent ───────────────────────────
        wants_booking = state.wants_booking if state else False
        if not wants_booking:
            for b_pat in cls.BOOKING_OFFER_PATTERNS:
                if re.search(b_pat, clean_text):
                    reasons.append("booking_offered_without_consent")
                    break

        # ── Result Assembly ──────────────────────────────────────────────────
        if reasons:
            fallback = cls._render_fallback_template(lang=lang, is_elder=is_elder)
            logger.warning(
                "Verifier failed reasons=%s lang=%s elder=%s",
                reasons, lang, is_elder,
            )
            return VerifierResult(
                passed=False,
                reasons=reasons,
                sanitized_reply=fallback,
            )

        return VerifierResult(
            passed=True,
            reasons=[],
            sanitized_reply=clean_text,
        )

    @classmethod
    def check_outbound_text(
        cls,
        text: str,
        allowed_template_patterns: Optional[List[str]] = None,
    ) -> VerifierResult:
        """
        Strict check for outbound WhatsApp messages or phone call scripts.
        Asserts no free-form text, no drug names, and matches known templates.
        """
        reasons: List[str] = []
        clean_text = text.strip()
        r_lower = clean_text.lower()

        # Outbound must never contain drugs or dosages
        lexicon = load_drug_lexicon()
        for drug in lexicon.get("generics", []) + lexicon.get("brands", []):
            if f" {drug} " in f" {r_lower} ":
                reasons.append("outbound_drug_detected")
                break

        for pat in cls.DIAGNOSIS_PATTERNS:
            if re.search(pat, clean_text):
                reasons.append("outbound_diagnosis_detected")
                break

        if allowed_template_patterns:
            matches_any = any(re.search(p, clean_text) for p in allowed_template_patterns)
            if not matches_any:
                reasons.append("outbound_template_mismatch")

        if reasons:
            return VerifierResult(passed=False, reasons=reasons, sanitized_reply=None)
        return VerifierResult(passed=True, reasons=[], sanitized_reply=clean_text)

    # ── Internal Helpers ─────────────────────────────────────────────────────

    @classmethod
    def _is_emergency_active(cls, state: ConversationState) -> bool:
        """Returns True if the conversation is in an emergency/immediate state."""
        if getattr(state, "fsm_state", None) in ("EMERGENCY_ACTIVE", "CRISIS_SUPPORT"):
            return True
        triage = state.triage_assessment or {}
        urgency = triage.get("urgency", "")
        if urgency == "immediate":
            return True
        if triage.get("is_emergency") is True:
            return True
        if triage.get("care_type") in ("emergency", "emergency_referral"):
            return True
        return False

    @classmethod
    def _check_grounding(cls, text: str, state: ConversationState) -> bool:
        """
        Returns True if text asserts a clinical symptom that does not appear in state context.
        """
        # Build set of all known symptoms mentioned by user or extracted in state
        known_tokens: Set[str] = set()
        for sym in state.extracted_symptoms:
            if isinstance(sym, dict):
                known_tokens.update(str(v).lower() for v in sym.values())
            else:
                known_tokens.add(str(sym).lower())

        for k, v in state.slots.items():
            known_tokens.add(str(k).lower())
            known_tokens.add(str(v).lower())

        for h in state.history:
            if isinstance(h, dict):
                known_tokens.add(h.get("content", "").lower())

        # Check if the text makes an assertive diagnosis/symptom claim:
        # e.g., "Since you have severe diabetes...", "Because of your fracture..."
        assertive_patterns = [
            r"(?i)\b(since\s+you\s+have|given\s+your|because\s+of\s+your|due\s+to\s+your)\s+([a-zA-Z\s]{3,20})\b",
            r"(?i)\b(aapke|aapko)\s+([a-zA-Z\s]{3,20})\s+ki\s+wajah\s+se\b",
        ]

        generic_terms = {"symptoms", "health need", "condition", "problem", "discomfort", "situation", "need"}
        for pat in assertive_patterns:
            match = re.search(pat, text)
            if match:
                claimed_symptom = match.group(2).strip().lower()
                if claimed_symptom in generic_terms or any(g in claimed_symptom for g in generic_terms):
                    continue
                for known in known_tokens:
                    if claimed_symptom in known or any(w in known for w in claimed_symptom.split() if len(w) > 3):
                        break
                else:
                    # Claimed symptom not found in any prior user turn or extracted state
                    return True

        return False

    @classmethod
    def _render_fallback_template(cls, lang: str, is_elder: bool) -> str:
        """Renders appropriate per-language fallback template."""
        if is_elder:
            template_file = "fallback_elder_hi.j2" if lang == "hi" else "fallback_elder_en.j2"
        elif lang == "hi":
            template_file = "fallback_hi.j2"
        elif lang == "hinglish":
            template_file = "fallback_hinglish.j2"
        else:
            template_file = "fallback_en.j2"

        path = TEMPLATES_DIR / template_file
        if path.is_file():
            try:
                return path.read_text(encoding="utf-8").strip()
            except Exception:
                pass

        if lang == "hi":
            return (
                "मदद के विकल्प तैयार हैं। किसी भी आपात स्थिति में तुरंत 112 या 108 पर कॉल करें।"
            )
        return (
            "Care navigation options have been prepared for your health need. "
            "In any emergency, please call 112 or ambulance 108 immediately."
        )
