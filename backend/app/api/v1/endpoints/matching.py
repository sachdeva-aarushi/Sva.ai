from fastapi import APIRouter, Depends
from app.schemas.matching import (
    RecommendationRequest,
    RecommendationResponse,
    MatchCandidateResponse,
)
from app.services.matching_service import MatchingService
from app.api.deps import get_matching_service
from app.core.config import settings

router = APIRouter(prefix="/matching", tags=["Caregiver Matching Engine"])


@router.post("/recommendations", response_model=RecommendationResponse)
async def generate_caregiver_recommendations(
    request: RecommendationRequest,
    matching_service: MatchingService = Depends(get_matching_service),
):
    """
    Step 4: Caregiver Eligibility and Multi-Signal Ranking.
    Applies hard eligibility rules first, followed by weighted multi-criteria ranking.
    Returns ranked candidates, score breakdowns, explanations, and provenance.
    """
    candidates = await matching_service.get_recommendations(
        case_id=request.case_id,
        weights_override=request.weights,
        max_candidates=request.max_candidates or 20,
    )

    serialized_candidates = []
    eligible_count = 0
    for c in candidates:
        if c.eligible:
            eligible_count += 1
        serialized_candidates.append(
            MatchCandidateResponse(
                caregiver_id=c.caregiver.id,
                caregiver_name=c.caregiver.name,
                care_category=c.caregiver.care_category.value,
                skills=c.caregiver.skills,
                qualifications=c.caregiver.qualifications,
                verification_status=c.caregiver.verification_status.value,
                languages=c.caregiver.languages,
                address=c.caregiver.address,
                distance_km=c.distance_km,
                rating=c.caregiver.rating,
                available_slots=c.caregiver.available_slots,
                provenance=c.caregiver.provenance,
                eligible=c.eligible,
                exclusion_reasons=c.exclusion_reasons,
                overall_score=c.overall_score,
                score_breakdown=c.score_breakdown,
                match_explanation=c.match_explanation,
            )
        )

    weights_dict = {
        "skill": request.weights.weight_skill if (request.weights and request.weights.weight_skill is not None) else settings.WEIGHT_SKILL,
        "distance": request.weights.weight_distance if (request.weights and request.weights.weight_distance is not None) else settings.WEIGHT_DISTANCE,
        "availability": request.weights.weight_availability if (request.weights and request.weights.weight_availability is not None) else settings.WEIGHT_AVAILABILITY,
        "language": request.weights.weight_language if (request.weights and request.weights.weight_language is not None) else settings.WEIGHT_LANGUAGE,
        "rating": request.weights.weight_rating if (request.weights and request.weights.weight_rating is not None) else settings.WEIGHT_RATING,
    }

    return RecommendationResponse(
        case_id=request.case_id,
        total_evaluated=len(serialized_candidates),
        eligible_count=eligible_count,
        ranked_candidates=serialized_candidates,
        weights_used=weights_dict,
    )
