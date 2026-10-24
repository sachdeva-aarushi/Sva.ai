from typing import List, Optional, Dict
from pydantic import BaseModel, Field

from app.domain.models import MatchCandidate, ScoreBreakdown


class MatchingWeightsOverride(BaseModel):
    weight_skill: Optional[float] = None
    weight_distance: Optional[float] = None
    weight_availability: Optional[float] = None
    weight_language: Optional[float] = None
    weight_rating: Optional[float] = None


class RecommendationRequest(BaseModel):
    case_id: str
    weights: Optional[MatchingWeightsOverride] = None
    max_candidates: Optional[int] = 20


class MatchCandidateResponse(BaseModel):
    caregiver_id: str
    caregiver_name: str
    care_category: str
    skills: List[str]
    qualifications: List[str]
    verification_status: str
    languages: List[str]
    address: str
    distance_km: float
    rating: float
    available_slots: List[str]
    provenance: str
    eligible: bool
    exclusion_reasons: List[str]
    overall_score: float
    score_breakdown: ScoreBreakdown
    match_explanation: str


class RecommendationResponse(BaseModel):
    case_id: str
    total_evaluated: int
    eligible_count: int
    ranked_candidates: List[MatchCandidateResponse]
    weights_used: Dict[str, float]
    disclaimer: str = (
        "Scores represent relative multi-criteria compatibility and must not be interpreted as "
        "probabilities. Missing availability is strictly treated as non-confirmed."
    )
