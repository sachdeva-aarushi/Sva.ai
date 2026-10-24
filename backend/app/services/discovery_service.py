from typing import List
from app.domain.models import CaregiverProfile
from app.schemas.caregiver import CaregiverSearchCriteria
from app.repositories.base import ICaregiverRepository
from app.integrations.discovery.base import ICaregiverDiscoveryProvider


class DiscoveryService:
    def __init__(
        self,
        discovery_provider: ICaregiverDiscoveryProvider,
        caregiver_repo: ICaregiverRepository,
    ):
        self.discovery_provider = discovery_provider
        self.caregiver_repo = caregiver_repo

    async def discover_and_index(self, criteria: CaregiverSearchCriteria) -> List[CaregiverProfile]:
        profiles = await self.discovery_provider.discover_caregivers(criteria)
        saved_profiles = []
        for profile in profiles:
            saved = await self.caregiver_repo.save(profile)
            saved_profiles.append(saved)
        return saved_profiles

    async def get_caregiver(self, caregiver_id: str) -> CaregiverProfile:
        from app.core.exceptions import EntityNotFoundException
        profile = await self.caregiver_repo.get_by_id(caregiver_id)
        if not profile:
            raise EntityNotFoundException("CaregiverProfile", caregiver_id)
        return profile
