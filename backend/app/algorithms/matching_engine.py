"""
backend/app/algorithms/matching_engine.py

Deterministic multi-signal caregiver matching engine.

Scoring formula (all weights configurable via settings / audience_profiles.yaml):
  score = w_skill  * skill_score
        + w_dist   * distance_score
        + w_avail  * availability_score
        + w_lang   * language_score
        + w_rating * bayesian_rating_score
        + w_rr     * response_rate_score

Hard eligibility gates (a failing gate sets overall_score = 0 and excludes the candidate):
  1. care_category must match (or overlapping qualification)
  2. geographic distance within serviceable radius
  3. VerificationStatus must be VERIFIED (never PENDING / UNVERIFIED / SUSPENDED)
  4. For urgency == "immediate": caregiver must have a confirmed slot

Zero-assumption availability rule:
  missing/empty available_slots → availability_score = 0.0 (never inferred)

Reason strings are built from ScoreBreakdown by format_explanation_from_breakdown()
— no LLM required.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any
import yaml

from app.domain.models import (
    CaregiverProfile,
    MatchCandidate,
    ScoreBreakdown,
    PatientCase,
)
from app.domain.enums import CareCategory, VerificationStatus
from app.algorithms.distance import haversine_distance_km
from app.core.config import settings

# ─────────────────────────── Knowledge loading ───────────────────────────────

KNOWLEDGE_DIR = Path(__file__).resolve().parent.parent / "knowledge"
SKILL_ONTOLOGY: Dict[str, Any] = {}
AUDIENCE_PROFILES: Dict[str, Any] = {}

try:
    with open(KNOWLEDGE_DIR / "skill_ontology.yaml", "r", encoding="utf-8") as _f:
        SKILL_ONTOLOGY = yaml.safe_load(_f) or {}
except Exception:
    pass

try:
    with open(KNOWLEDGE_DIR / "audience_profiles.yaml", "r", encoding="utf-8") as _f:
        AUDIENCE_PROFILES = yaml.safe_load(_f) or {}
except Exception:
    pass

_POSITIVE_TAGS_EN = set(
    SKILL_ONTOLOGY.get("review_tags_positive", {}).get("en", [
        "punctual", "professional", "gentle", "experienced",
        "patient", "caring", "thorough", "excellent",
    ])
)
_POSITIVE_TAGS_HI = set(
    SKILL_ONTOLOGY.get("review_tags_positive", {}).get("hi", [
        "samay par aaye", "bahut achhe", "anubhavi",
        "sahayak", "dhyan se",
    ])
)
_ALL_POSITIVE_TAGS = _POSITIVE_TAGS_EN | _POSITIVE_TAGS_HI


# ─────────────────────────── Engine ──────────────────────────────────────────

class CaregiverMatchingEngine:
    """
    Deterministic multi-signal caregiver matching engine.

    Constructor:
      audience — optional audience key from audience_profiles.yaml; overrides weights.
    """

    def __init__(
        self,
        weight_skill: float = settings.WEIGHT_SKILL,
        weight_distance: float = settings.WEIGHT_DISTANCE,
        weight_availability: float = settings.WEIGHT_AVAILABILITY,
        weight_language: float = settings.WEIGHT_LANGUAGE,
        weight_rating: float = settings.WEIGHT_RATING,
        weight_response_rate: float = 0.10,
        max_service_radius_km: float = settings.MAX_SERVICE_RADIUS_KM,
        audience: Optional[str] = None,
    ):
        self.weight_skill = weight_skill
        self.weight_distance = weight_distance
        self.weight_availability = weight_availability
        self.weight_language = weight_language
        self.weight_rating = weight_rating
        self.weight_response_rate = weight_response_rate
        self.max_service_radius_km = max_service_radius_km

        # Per-audience weight overrides from audience_profiles.yaml
        if audience and audience in AUDIENCE_PROFILES:
            prof = AUDIENCE_PROFILES[audience]
            self.weight_skill = prof.get("weight_skill", self.weight_skill)
            self.weight_distance = prof.get("weight_distance", self.weight_distance)
            self.weight_availability = prof.get("weight_availability", self.weight_availability)
            self.weight_language = prof.get("weight_language", self.weight_language)
            self.weight_rating = prof.get("weight_rating", self.weight_rating)
            self.weight_response_rate = prof.get("weight_response_rate", self.weight_response_rate)

    # ─────────────── Hard eligibility gate ───────────────────────────────────

    def evaluate_eligibility(
        self,
        caregiver: CaregiverProfile,
        target_category: CareCategory,
        patient_lat: Optional[float],
        patient_lon: Optional[float],
        max_radius_km: Optional[float] = None,
        require_slot: bool = False,
    ) -> Tuple[bool, List[str], float]:
        """
        Applies hard exclusion gates in order:
          1. Care category match
          2. Geographic distance ≤ radius
          3. VerificationStatus == VERIFIED
          4. Slot required (for urgent/immediate) → must have available_slots

        Returns (is_eligible, exclusion_reasons, distance_km).
        """
        radius = max_radius_km or self.max_service_radius_km
        exclusions: List[str] = []

        # Gate 1: care category
        if caregiver.care_category != target_category:
            exclusions.append(
                f"Care category mismatch: requested '{target_category.value}', "
                f"caregiver provides '{caregiver.care_category.value}'"
            )

        # Gate 2: distance
        distance_km = haversine_distance_km(
            patient_lat, patient_lon, caregiver.latitude, caregiver.longitude
        )
        if distance_km > radius:
            exclusions.append(
                f"Geographic distance {distance_km:.1f} km exceeds maximum service radius of {radius:.0f} km"
            )

        # Gate 3: verification
        if caregiver.verification_status != VerificationStatus.VERIFIED:
            exclusions.append("Caregiver credentials are unverified")

        # Gate 4: slot required (urgent cases)
        if require_slot and not caregiver.available_slots:
            exclusions.append("No confirmed availability slot for urgent case")

        return len(exclusions) == 0, exclusions, distance_km

    # ─────────────── Signal scorers ──────────────────────────────────────────

    def compute_bayesian_rating(
        self,
        caregiver: CaregiverProfile,
        m: float = 5.0,
        c_prior: float = 4.2,
    ) -> float:
        """
        Bayesian-smoothed rating: (v×R + m×C) / (v + m), normalised to [0, 1].
        m controls how much prior weight is applied for low-visit caregivers.
        """
        v = float(getattr(caregiver, "total_visits", 10))
        r = float(caregiver.rating)
        bayesian = (v * r + m * c_prior) / (v + m)
        return round(min(1.0, max(0.0, bayesian / 5.0)), 3)

    def compute_skill_score(
        self,
        caregiver: CaregiverProfile,
        target_category: CareCategory,
        extracted_symptoms: List[str],
    ) -> float:
        """
        Clinical skill ontology fit score:
          base_score = 0.8  (role-compatible)
          +bonus      for each symptom-required skill the caregiver holds (max +0.2)

        Also checks care_type_to_skills gate: if caregiver has zero overlap with the
        role's must-have skills the base is lowered to 0.6 (soft penalty, not a hard gate).
        """
        if caregiver.care_category != target_category:
            return 0.0

        cg_skills_lower = {s.lower() for s in caregiver.skills}

        # Soft role-compatibility check against care_type_to_skills
        care_type_required = set(
            SKILL_ONTOLOGY.get("care_type_to_skills", {}).get(target_category.value, [])
        )
        role_overlap = len(care_type_required & cg_skills_lower)
        base_score = 0.8 if (not care_type_required or role_overlap > 0) else 0.6

        # Symptom-required skill bonus
        required_for_symptoms: set = set()
        symptom_map = SKILL_ONTOLOGY.get("symptom_to_skills", {})
        for sym in extracted_symptoms:
            sym_l = sym.lower()
            for key, skills in symptom_map.items():
                if key in sym_l or sym_l in key:
                    required_for_symptoms.update(skills)

        matches = sum(
            1 for req in required_for_symptoms
            if any(req in cs or cs in req for cs in cg_skills_lower)
        )
        bonus = min(0.2, matches * 0.05) if required_for_symptoms else 0.0

        # Fallback: direct keyword match on symptom names
        if not bonus:
            bonus = min(0.2, sum(
                0.05 for sym in extracted_symptoms
                if any(sym.lower() in sk or sk in sym.lower() for sk in cg_skills_lower)
            ))

        return round(min(1.0, base_score + bonus), 3)

    def compute_distance_score(self, distance_km: float, max_radius_km: float) -> float:
        """Linear proximity decay: 1.0 at same location, 0.0 at or beyond radius."""
        if distance_km == float("inf") or distance_km > max_radius_km:
            return 0.0
        return round(max(0.0, 1.0 - (distance_km / max_radius_km)), 3)

    def compute_availability_score(
        self,
        caregiver: CaregiverProfile,
        scheduling_preference: Optional[str],
    ) -> float:
        """
        Strict zero-assumption availability:
          - empty slots  → 0.0  (never inferred as available)
          - slots exist, no preference → 0.8
          - preference matches a slot → 1.0
          - no match → 0.0
        """
        if not caregiver.available_slots:
            return 0.0

        if not scheduling_preference:
            return 0.8

        pref = scheduling_preference.lower()
        slots_lower = [s.lower() for s in caregiver.available_slots]
        if pref in slots_lower or "same_day" in slots_lower:
            return 1.0
        return 0.0

    def compute_language_score(
        self,
        caregiver: CaregiverProfile,
        preferred_language: str,
    ) -> float:
        """Language compatibility for Indian multilingual context."""
        pref = preferred_language.strip().lower()
        cg_langs = {lang.strip().lower() for lang in caregiver.languages}

        if pref in cg_langs:
            return 1.0
        if pref in ("hinglish", "hindi") and ("hindi" in cg_langs or "hinglish" in cg_langs):
            return 1.0
        if pref == "hinglish" and "english" in cg_langs:
            return 0.7
        return 0.0

    def compute_rating_score(
        self, caregiver: CaregiverProfile, use_bayesian: bool = True
    ) -> float:
        """Normalised rating score; defaults to Bayesian smoothing."""
        if use_bayesian:
            return self.compute_bayesian_rating(caregiver)
        if caregiver.rating <= 0.0:
            return 0.0
        return round(min(1.0, caregiver.rating / 5.0), 3)

    def compute_review_tags_score(self, tags: List[str]) -> float:
        """
        Score from verified patient review tags.
          no tags        → 0.5 (neutral)
          1+ positive    → 0.5 + 0.1 * matches, capped at 1.0
        """
        if not tags:
            return 0.5
        matches = sum(1 for t in tags if t.lower().strip() in _ALL_POSITIVE_TAGS)
        return round(min(1.0, 0.5 + 0.1 * matches), 3)

    def compute_response_rate(
        self,
        caregiver: CaregiverProfile,
        campaign_history: Optional[List[Dict[str, Any]]] = None,
    ) -> float:
        """
        Historical accept-rate for campaign invites with Bayesian Laplace smoothing.
        """
        from app.algorithms.review_analysis import compute_response_rate as calc_rr
        return calc_rr(caregiver, campaign_history)

    # ─────────────── Explanation template (no LLM) ────────────────────────────

    def format_explanation_from_breakdown(
        self,
        caregiver: CaregiverProfile,
        breakdown: ScoreBreakdown,
        distance_km: float,
        lang: str = "en",
        matched_skills: Optional[List[str]] = None,
        review_tags: Optional[List[str]] = None,
    ) -> str:
        """
        Builds a natural-language reason string from ScoreBreakdown — zero LLM.
        """
        from app.algorithms.matching_explanation import format_explanation_template
        return format_explanation_template(
            caregiver=caregiver,
            breakdown=breakdown,
            distance_km=distance_km,
            lang=lang,
            matched_skills=matched_skills,
            review_tags=review_tags,
        )

    format_explanation = format_explanation_from_breakdown

    async def polish_explanation(
        self,
        explanation: str,
        caregiver: CaregiverProfile,
        state: Optional[Any] = None,
        profile: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Polishes explanation with LLM, strictly guarded by Verifier output safety gate."""
        from app.algorithms.matching_explanation import polish_explanation_with_llm
        return await polish_explanation_with_llm(
            explanation=explanation,
            caregiver=caregiver,
            state=state,
            profile=profile,
        )

    # kept for backward compat (used by older code)
    def generate_explanation(
        self,
        caregiver: CaregiverProfile,
        distance_km: float,
        preferred_language: str,
        scheduling_preference: Optional[str],
        score: float,
    ) -> str:
        """Human-readable spoken reason (legacy path; delegates to breakdown template)."""
        lang_str = preferred_language if preferred_language.lower() in {
            lang.lower() for lang in caregiver.languages
        } else (caregiver.languages[0] if caregiver.languages else "English")
        dist_str = f"{distance_km:.1f} km away" if distance_km != float("inf") else "in your city"
        slot_str = caregiver.available_slots[0] if caregiver.available_slots else "pending confirmation"
        return (
            f"{caregiver.name} is {dist_str}, speaks {lang_str}, "
            f"has a {caregiver.rating:.1f}★ rating, and is available for {slot_str}."
        )

    # ─────────────── Candidate scoring ───────────────────────────────────────

    def score_candidate(
        self,
        caregiver: CaregiverProfile,
        target_category: CareCategory,
        patient_case: PatientCase,
        max_radius_km: Optional[float] = None,
        require_slot: bool = False,
        review_tags: Optional[List[str]] = None,
        preferred_language: Optional[str] = None,
    ) -> MatchCandidate:
        """
        Scores an individual caregiver candidate against a patient case.

        Args:
          require_slot   — True for urgent/immediate cases (gate 4 activates).
          review_tags    — verified patient review tags for this caregiver.
          preferred_language — override patient_case.preferred_language if provided.
        """
        radius = max_radius_km or self.max_service_radius_km
        is_eligible, exclusion_reasons, distance_km = self.evaluate_eligibility(
            caregiver,
            target_category,
            patient_case.latitude,
            patient_case.longitude,
            radius,
            require_slot=require_slot,
        )

        lang = preferred_language or patient_case.preferred_language
        symptom_names = [s.symptom for s in patient_case.extracted_symptoms]

        # Always compute all 6 signals (needed for breakdown even on ineligible)
        skill_score = self.compute_skill_score(caregiver, target_category, symptom_names)
        distance_score = self.compute_distance_score(distance_km, radius)
        avail_score = self.compute_availability_score(caregiver, patient_case.scheduling_preference)
        lang_score = self.compute_language_score(caregiver, lang)
        rating_score = self.compute_rating_score(caregiver, use_bayesian=True)
        tags_score = self.compute_review_tags_score(review_tags or [])
        rr_score = self.compute_response_rate(caregiver)

        breakdown = ScoreBreakdown(
            skill_match=skill_score,
            distance_score=distance_score,
            availability_score=avail_score,
            language_match=lang_score,
            rating_score=rating_score,
            review_tags_score=tags_score,
            response_rate=rr_score,
        )

        if not is_eligible:
            return MatchCandidate(
                caregiver=caregiver,
                eligible=False,
                exclusion_reasons=exclusion_reasons,
                overall_score=0.0,
                score_breakdown=breakdown,
                match_explanation=f"Ineligible: {'; '.join(exclusion_reasons)}",
                distance_km=distance_km if distance_km != float("inf") else -1.0,
            )

        # Weighted multi-signal formula (6 signals)
        overall = (
            self.weight_skill * skill_score
            + self.weight_distance * distance_score
            + self.weight_availability * avail_score
            + self.weight_language * lang_score
            + self.weight_rating * rating_score
            + self.weight_response_rate * rr_score
        )
        overall_score = round(overall, 3)
        explanation = self.format_explanation_from_breakdown(
            caregiver, breakdown, distance_km, lang=lang.lower()[:2]
        )

        return MatchCandidate(
            caregiver=caregiver,
            eligible=True,
            exclusion_reasons=[],
            overall_score=overall_score,
            score_breakdown=breakdown,
            match_explanation=explanation,
            distance_km=distance_km if distance_km != float("inf") else -1.0,
        )

    # ─────────────── Candidate ranking ───────────────────────────────────────

    def rank_candidates(
        self,
        caregivers: List[CaregiverProfile],
        target_category: CareCategory,
        patient_case: PatientCase,
        max_radius_km: Optional[float] = None,
        require_slot: bool = False,
    ) -> List[MatchCandidate]:
        """
        Scores and ranks all candidates deterministically.

        Sort order:
          1. Eligible first  (True > False)
          2. overall_score descending
          3. distance ascending (closer is better)
          4. rating descending
          5. caregiver id ascending (tiebreaker)
        """
        candidates = [
            self.score_candidate(c, target_category, patient_case, max_radius_km, require_slot)
            for c in caregivers
        ]

        def _key(c: MatchCandidate):
            dist_val = c.distance_km if c.distance_km >= 0 else 999_999.0
            return (
                1 if c.eligible else 0,
                c.overall_score,
                -dist_val,
                c.caregiver.rating,
                c.caregiver.id,
            )

        candidates.sort(key=_key, reverse=True)
        return candidates
