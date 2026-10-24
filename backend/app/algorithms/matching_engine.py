import os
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

# Load skill ontology and audience profiles data if available
KNOWLEDGE_DIR = Path(__file__).resolve().parent.parent / "knowledge"
SKILL_ONTOLOGY: Dict[str, Any] = {}
AUDIENCE_PROFILES: Dict[str, Any] = {}

try:
    with open(KNOWLEDGE_DIR / "skill_ontology.yaml", "r", encoding="utf-8") as f:
        SKILL_ONTOLOGY = yaml.safe_load(f) or {}
except Exception:
    pass

try:
    with open(KNOWLEDGE_DIR / "audience_profiles.yaml", "r", encoding="utf-8") as f:
        AUDIENCE_PROFILES = yaml.safe_load(f) or {}
except Exception:
    pass


class CaregiverMatchingEngine:
    """
    Deterministic multi-signal caregiver matching engine.
    Applies hard eligibility rules followed by weighted multi-criteria ranking:
      score = w_skill*skill_match + w_dist*distance_score + w_avail*availability + w_lang*language_match + w_rating*rating
    Supports Bayesian rating, clinical skill ontology fit, and audience profile weight overrides.
    """

    def __init__(
        self,
        weight_skill: float = settings.WEIGHT_SKILL,
        weight_distance: float = settings.WEIGHT_DISTANCE,
        weight_availability: float = settings.WEIGHT_AVAILABILITY,
        weight_language: float = settings.WEIGHT_LANGUAGE,
        weight_rating: float = settings.WEIGHT_RATING,
        max_service_radius_km: float = settings.MAX_SERVICE_RADIUS_KM,
        audience: Optional[str] = None,
    ):
        self.weight_skill = weight_skill
        self.weight_distance = weight_distance
        self.weight_availability = weight_availability
        self.weight_language = weight_language
        self.weight_rating = weight_rating
        self.max_service_radius_km = max_service_radius_km

        # Apply per-audience weight overrides if specified
        if audience and audience in AUDIENCE_PROFILES:
            prof = AUDIENCE_PROFILES[audience]
            self.weight_skill = prof.get("weight_skill", self.weight_skill)
            self.weight_distance = prof.get("weight_distance", self.weight_distance)
            self.weight_availability = prof.get("weight_availability", self.weight_availability)
            self.weight_language = prof.get("weight_language", self.weight_language)
            self.weight_rating = prof.get("weight_rating", self.weight_rating)

    def compute_bayesian_rating(
        self,
        caregiver: CaregiverProfile,
        m: float = 5.0,
        c_prior: float = 4.2,
    ) -> float:
        """
        Computes Bayesian smoothed rating: (v * R + m * C) / (v + m).
        Normalizes to [0.0, 1.0].
        """
        v = float(getattr(caregiver, "total_visits", 10))
        r = float(caregiver.rating)
        bayesian = (v * r + m * c_prior) / (v + m)
        return round(min(1.0, max(0.0, bayesian / 5.0)), 3)

    def evaluate_eligibility(
        self,
        caregiver: CaregiverProfile,
        target_category: CareCategory,
        patient_lat: Optional[float],
        patient_lon: Optional[float],
        max_radius_km: Optional[float] = None,
    ) -> Tuple[bool, List[str], float]:
        """
        Applies hard exclusion rules:
        1. Care category match (or explicit overlapping qualification).
        2. Geographic distance within serviceable radius.
        3. Verification status (must not be unverified / suspended).
        """
        radius = max_radius_km or self.max_service_radius_km
        exclusion_reasons: List[str] = []

        # 1. Care category check
        if caregiver.care_category != target_category:
            exclusion_reasons.append(
                f"Care category mismatch: requested '{target_category.value}', caregiver provides '{caregiver.care_category.value}'"
            )

        # 2. Distance check
        distance_km = haversine_distance_km(
            patient_lat, patient_lon, caregiver.latitude, caregiver.longitude
        )
        if distance_km > radius:
            exclusion_reasons.append(
                f"Geographic distance {distance_km} km exceeds maximum service radius of {radius} km"
            )

        # 3. Verification check (Hard gate: verified only)
        if caregiver.verification_status != VerificationStatus.VERIFIED:
            exclusion_reasons.append("Caregiver credentials are unverified")

        is_eligible = len(exclusion_reasons) == 0
        return is_eligible, exclusion_reasons, distance_km

    def compute_skill_score(
        self,
        caregiver: CaregiverProfile,
        target_category: CareCategory,
        extracted_symptoms: List[str],
    ) -> float:
        """
        Evaluates clinical and category alignment using knowledge/skill_ontology.yaml.
        """
        if caregiver.care_category != target_category:
            return 0.0

        base_score = 0.8
        caregiver_skills_lower = [s.lower() for s in caregiver.skills]

        # Gather required skills from ontology
        required_skills = set()
        symptom_map = SKILL_ONTOLOGY.get("symptom_to_skills", {})
        for sym in extracted_symptoms:
            sym_l = sym.lower()
            for key, skills in symptom_map.items():
                if key in sym_l or sym_l in key:
                    required_skills.update(skills)

        # Calculate matching skills
        matches = 0
        for req in required_skills:
            if any(req in cs or cs in req for cs in caregiver_skills_lower):
                matches += 1

        bonus = min(0.2, matches * 0.1) if required_skills else 0.0
        # Check direct keyword matches as fallback
        if not bonus:
            for sym in extracted_symptoms:
                sym_l = sym.lower()
                if any(sym_l in skill or skill in sym_l for skill in caregiver_skills_lower):
                    bonus += 0.1
            bonus = min(0.2, bonus)

        return round(min(1.0, base_score + bonus), 3)

    def compute_distance_score(self, distance_km: float, max_radius_km: float) -> float:
        """
        Distance score normalized from 0.0 to 1.0.
        Closer candidates get higher score. Beyond radius gets 0.0.
        """
        if distance_km == float("inf") or distance_km > max_radius_km:
            return 0.0
        # Linear proximity decay
        score = max(0.0, 1.0 - (distance_km / max_radius_km))
        return round(score, 3)

    def compute_availability_score(
        self,
        caregiver: CaregiverProfile,
        scheduling_preference: Optional[str],
    ) -> float:
        """
        Strict availability matching.
        Missing availability is strictly treated as non-confirmed (0.0).
        """
        if not caregiver.available_slots:
            return 0.0

        if not scheduling_preference:
            # If no specific slot requested, having any active availability gives partial score
            return 0.8

        pref_lower = scheduling_preference.lower()
        slots_lower = [s.lower() for s in caregiver.available_slots]

        if pref_lower in slots_lower or "same_day" in slots_lower:
            return 1.0
        return 0.0

    def compute_language_score(
        self,
        caregiver: CaregiverProfile,
        preferred_language: str,
    ) -> float:
        """
        Evaluates language compatibility for Indian multilingual context.
        """
        pref = preferred_language.strip().lower()
        caregiver_langs = [lang.strip().lower() for lang in caregiver.languages]

        if pref in caregiver_langs:
            return 1.0

        # Hinglish compatibility with Hindi or English
        if pref in ["hinglish", "hindi"] and ("hindi" in caregiver_langs or "hinglish" in caregiver_langs):
            return 1.0

        # Partial credit for English if patient speaks Hinglish
        if pref == "hinglish" and "english" in caregiver_langs:
            return 0.7

        return 0.0

    def compute_rating_score(self, caregiver: CaregiverProfile, use_bayesian: bool = False) -> float:
        """
        Normalizes 5-star rating scale to [0.0, 1.0].
        Optionally uses Bayesian smoothing.
        """
        if use_bayesian:
            return self.compute_bayesian_rating(caregiver)
        if caregiver.rating <= 0.0:
            return 0.0
        return round(min(1.0, caregiver.rating / 5.0), 3)

    def compute_review_tags_score(self, tags: List[str]) -> float:
        """
        Computes score bonus from verified review tags.
        """
        positive_tags = {"punctual", "time par aaye", "patient", "polite", "professional", "gentle", "experienced"}
        if not tags:
            return 0.5
        matches = sum(1 for t in tags if t.lower().strip() in positive_tags)
        return round(min(1.0, 0.5 + 0.1 * matches), 3)

    def compute_response_rate(self, caregiver: CaregiverProfile) -> float:
        """
        Estimates caregiver historical response rate (default 0.95).
        """
        return 0.95

    def format_explanation_from_breakdown(
        self,
        caregiver: CaregiverProfile,
        breakdown: ScoreBreakdown,
        distance_km: float,
        lang: str = "en",
    ) -> str:
        """
        Builds explanation string from ScoreBreakdown using template without LLM.
        """
        dist_str = f"{distance_km:.1f} km away" if distance_km != float("inf") and distance_km >= 0 else "in your area"
        slot_str = caregiver.available_slots[0] if caregiver.available_slots else "flexible timing"
        if lang == "hi":
            return f"{caregiver.name} {dist_str} हैं, {caregiver.rating:.1f}★ रेटिंग है और {slot_str} स्लॉट में उपलब्ध हैं।"
        return f"{caregiver.name} is {dist_str}, rated {caregiver.rating:.1f}★, and available for {slot_str}."

    def generate_explanation(
        self,
        caregiver: CaregiverProfile,
        distance_km: float,
        preferred_language: str,
        scheduling_preference: Optional[str],
        score: float,
    ) -> str:
        """
        Generates human-readable spoken reason as described in sva.ai design doc:
        e.g., 'Ritu is 2.1 km away, speaks Hindi, and is free at 4 PM.'
        """
        lang_str = preferred_language if preferred_language in caregiver.languages else (caregiver.languages[0] if caregiver.languages else "English")
        dist_str = f"{distance_km:.1f} km away" if distance_km != float("inf") else "in your city"
        slot_str = caregiver.available_slots[0] if caregiver.available_slots else "pending confirmation"

        return (
            f"{caregiver.name} is {dist_str}, speaks {lang_str}, has a {caregiver.rating:.1f}★ rating, "
            f"and is available for {slot_str}."
        )

    def score_candidate(
        self,
        caregiver: CaregiverProfile,
        target_category: CareCategory,
        patient_case: PatientCase,
        max_radius_km: Optional[float] = None,
    ) -> MatchCandidate:
        """
        Scores an individual caregiver candidate.
        """
        radius = max_radius_km or self.max_service_radius_km
        is_eligible, exclusion_reasons, distance_km = self.evaluate_eligibility(
            caregiver,
            target_category,
            patient_case.latitude,
            patient_case.longitude,
            radius,
        )

        symptom_names = [s.symptom for s in patient_case.extracted_symptoms]
        skill_score = self.compute_skill_score(caregiver, target_category, symptom_names)
        distance_score = self.compute_distance_score(distance_km, radius)
        avail_score = self.compute_availability_score(caregiver, patient_case.scheduling_preference)
        lang_score = self.compute_language_score(caregiver, patient_case.preferred_language)
        rating_score = self.compute_rating_score(caregiver)

        breakdown = ScoreBreakdown(
            skill_match=skill_score,
            distance_score=distance_score,
            availability_score=avail_score,
            language_match=lang_score,
            rating_score=rating_score,
        )

        if not is_eligible:
            # Candidate excluded by hard eligibility
            overall_score = 0.0
            explanation = f"Ineligible: {'; '.join(exclusion_reasons)}"
        else:
            # Weighted multi-signal formula
            overall = (
                self.weight_skill * skill_score
                + self.weight_distance * distance_score
                + self.weight_availability * avail_score
                + self.weight_language * lang_score
                + self.weight_rating * rating_score
            )
            overall_score = round(overall, 3)
            explanation = self.generate_explanation(
                caregiver,
                distance_km,
                patient_case.preferred_language,
                patient_case.scheduling_preference,
                overall_score,
            )

        return MatchCandidate(
            caregiver=caregiver,
            eligible=is_eligible,
            exclusion_reasons=exclusion_reasons,
            overall_score=overall_score,
            score_breakdown=breakdown,
            match_explanation=explanation,
            distance_km=distance_km if distance_km != float("inf") else -1.0,
        )

    def rank_candidates(
        self,
        caregivers: List[CaregiverProfile],
        target_category: CareCategory,
        patient_case: PatientCase,
        max_radius_km: Optional[float] = None,
    ) -> List[MatchCandidate]:
        """
        Ranks all caregiver candidates deterministically.
        Eligible candidates appear first, sorted by score descending, then distance ascending,
        then rating descending, then ID.
        Ineligible candidates appear at the end with exclusion explanations.
        """
        candidates: List[MatchCandidate] = []
        for c in caregivers:
            candidate = self.score_candidate(c, target_category, patient_case, max_radius_km)
            candidates.append(candidate)

        # Deterministic sorting:
        # 1. Eligible first (True > False)
        # 2. Overall score descending
        # 3. Distance ascending (handle -1.0 distance by treating as high distance)
        # 4. Rating descending
        # 5. Caregiver ID ascending
        def sort_key(c: MatchCandidate):
            dist_val = c.distance_km if c.distance_km >= 0 else 999999.0
            return (
                1 if c.eligible else 0,
                c.overall_score,
                -dist_val,
                c.caregiver.rating,
                -len(c.caregiver.id),
                c.caregiver.id,
            )

        candidates.sort(key=sort_key, reverse=True)
        return candidates
