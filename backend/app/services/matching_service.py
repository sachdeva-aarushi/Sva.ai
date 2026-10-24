from typing import List, Optional, Dict
from app.domain.models import MatchCandidate, PatientCase, CaregiverProfile
from app.domain.enums import CareCategory
from app.algorithms.matching_engine import CaregiverMatchingEngine
from app.schemas.matching import MatchingWeightsOverride
from app.repositories.base import ICaregiverRepository, IPatientCaseRepository, ITriageAssessmentRepository
from app.services.triage_service import TriageService
from app.core.exceptions import EntityNotFoundException, EmergencyTriageException
from app.core.config import settings


class MatchingService:
    def __init__(
        self,
        case_repo: IPatientCaseRepository,
        triage_service: TriageService,
        caregiver_repo: ICaregiverRepository,
    ):
        self.case_repo = case_repo
        self.triage_service = triage_service
        self.caregiver_repo = caregiver_repo

    async def get_recommendations(
        self,
        case_id: str,
        weights_override: Optional[MatchingWeightsOverride] = None,
        max_candidates: int = 20,
    ) -> List[MatchCandidate]:
        case = await self.case_repo.get_by_id(case_id)
        if not case:
            raise EntityNotFoundException("PatientCase", case_id)

        # 1. Triage safety check
        triage = await self.triage_service.assess_case(case_id)
        if triage.is_emergency:
            raise EmergencyTriageException(
                f"Emergency red flag detected ({', '.join(triage.red_flags)}). "
                "Ordinary caregiver matching is stopped. Immediate emergency dispatch is required."
            )

        # 2. Configure engine with default or overridden weights
        w_skill = weights_override.weight_skill if (weights_override and weights_override.weight_skill is not None) else settings.WEIGHT_SKILL
        w_dist = weights_override.weight_distance if (weights_override and weights_override.weight_distance is not None) else settings.WEIGHT_DISTANCE
        w_avail = weights_override.weight_availability if (weights_override and weights_override.weight_availability is not None) else settings.WEIGHT_AVAILABILITY
        w_lang = weights_override.weight_language if (weights_override and weights_override.weight_language is not None) else settings.WEIGHT_LANGUAGE
        w_rating = weights_override.weight_rating if (weights_override and weights_override.weight_rating is not None) else settings.WEIGHT_RATING

        engine = CaregiverMatchingEngine(
            weight_skill=w_skill,
            weight_distance=w_dist,
            weight_availability=w_avail,
            weight_language=w_lang,
            weight_rating=w_rating,
            max_service_radius_km=settings.MAX_SERVICE_RADIUS_KM,
        )

        # 3. Retrieve caregivers for the triage category
        target_category = triage.care_category
        caregivers = await self.caregiver_repo.list_all()
        if not caregivers:
            # If repo is empty, return empty list
            return []

        ranked = engine.rank_candidates(
            caregivers=caregivers,
            target_category=target_category,
            patient_case=case,
            max_radius_km=settings.MAX_SERVICE_RADIUS_KM,
        )

        return ranked[:max_candidates]
