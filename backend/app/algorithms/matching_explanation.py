"""
backend/app/algorithms/matching_explanation.py

Explanation generation for matched caregiver recommendations.
Features:
1. Deterministic template function format_explanation_template() (zero LLM).
2. Optional LLM polish step polish_explanation_with_llm() strictly guarded by Verifier.
"""
from __future__ import annotations

import logging
from typing import Optional, List, Dict, Any

from app.domain.models import CaregiverProfile, ScoreBreakdown
from app.agents.state import ConversationState
from app.agents.verifier import Verifier
from app.llm.router import LLMRouter

logger = logging.getLogger(__name__)


def format_explanation_template(
    caregiver: CaregiverProfile,
    breakdown: ScoreBreakdown,
    distance_km: float,
    lang: str = "en",
    matched_skills: Optional[List[str]] = None,
    review_tags: Optional[List[str]] = None,
) -> str:
    """
    Builds a deterministic, factual explanation string for why this caregiver was recommended.
    Zero LLM involved. Adheres strictly to Sva safety invariants.
    """
    lang_code = lang.lower().strip()
    dist_str = f"{distance_km:.1f} km away" if 0 <= distance_km < float("inf") else "in your locality"
    slot_str = caregiver.available_slots[0] if caregiver.available_slots else "flexible timing"
    lang_str = ", ".join(caregiver.languages[:2]) if caregiver.languages else "Hindi & English"
    rating_str = f"{caregiver.rating:.1f}★"

    # Skill highlight
    if matched_skills:
        clean_skills = [s.replace("_", " ") for s in matched_skills[:2]]
        skills_summary_en = f"specialised in {', '.join(clean_skills)}"
        skills_summary_hi = f"{', '.join(clean_skills)} में कुशल"
    elif breakdown.skill_match >= 0.8:
        skills_summary_en = "strong clinical skill match"
        skills_summary_hi = "उच्च कौशल मिलान"
    else:
        skills_summary_en = "good clinical background"
        skills_summary_hi = "अनुभवी स्वास्थ्यकर्मी"

    # Review badge highlight
    review_badges_en = ""
    review_badges_hi = ""
    if review_tags:
        cleaned_tags = [t.replace("_", " ") for t in review_tags[:2]]
        review_badges_en = f" (patient reviews: {', '.join(cleaned_tags)})"
        review_badges_hi = f" (मरीज़ समीक्षा: {', '.join(cleaned_tags)})"

    if lang_code == "hi":
        dist_hi = f"{distance_km:.1f} km दूर" if 0 <= distance_km < float("inf") else "आपके area में"
        return (
            f"{caregiver.name} {dist_hi} हैं, {rating_str} रेटिंग है{review_badges_hi}, "
            f"{lang_str} में दक्ष हैं, {skills_summary_hi} और {slot_str} पर उपलब्ध हैं।"
        )
    elif lang_code == "hinglish":
        return (
            f"{caregiver.name} {dist_str} hain, {rating_str} verified rating hai{review_badges_en}, "
            f"{lang_str} bolte hain aur {slot_str} ke liye available hain — {skills_summary_en}."
        )

    # Default English
    return (
        f"{caregiver.name} is {dist_str}, rated {rating_str}{review_badges_en}, "
        f"speaks {lang_str}, and is available for {slot_str} — {skills_summary_en}."
    )


async def polish_explanation_with_llm(
    explanation: str,
    caregiver: CaregiverProfile,
    state: Optional[ConversationState] = None,
    profile: Optional[Dict[str, Any]] = None,
    llm_router: Optional[LLMRouter] = None,
) -> str:
    """
    Optionally polishes the deterministic explanation with an LLM for conversational tone.
    GUARDED BY VERIFIER:
      - If the polished text fails Verifier.check (e.g. introduces diagnosis, drugs, promises),
        the deterministic explanation is returned unchanged.
      - If LLM call fails, times out, or router is unavailable, returns deterministic explanation.
    """
    router = llm_router or LLMRouter()
    p = profile or (state.profile if state else {}) or {}
    lang = state.language if state else p.get("language", "en")

    system_prompt = (
        "You are Sva's clinical care coordinator. "
        "Rewrite the following caregiver match explanation to sound natural, polite, and warm. "
        "RULES:\n"
        "1. DO NOT add any disease diagnoses, medical conditions, or health claims.\n"
        "2. DO NOT mention drug names or medication dosages.\n"
        "3. DO NOT make any guarantees or probability statements (no 100%, no 'guaranteed').\n"
        "4. Keep the explanation under 35 words.\n"
        "5. Output ONLY the rewritten explanation sentence."
    )

    user_prompt = f"Caregiver: {caregiver.name}\nBase Explanation: {explanation}\nLanguage: {lang}"

    try:
        candidate_reply = await router.complete(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            prompt_version="caregiver_explanation_polish_v1",
            timeout=3.0,
            json_mode=False,
        )

        if not candidate_reply or not candidate_reply.strip():
            logger.info("LLM polish returned empty text; falling back to template explanation")
            return explanation

        clean_candidate = candidate_reply.strip().strip('"').strip("'")

        # ── VERIFIER SAFETY GATE ──
        verdict = Verifier.check(
            reply=clean_candidate,
            state=state,
            profile=profile,
        )

        if verdict.passed:
            logger.info("Polished explanation passed Verifier check")
            return clean_candidate
        else:
            logger.warning(
                "Polished explanation failed Verifier check reasons=%s. Falling back to template.",
                verdict.reasons,
            )
            return explanation

    except Exception as exc:
        logger.warning("LLM polish step error: %s. Using template explanation.", exc)
        return explanation
