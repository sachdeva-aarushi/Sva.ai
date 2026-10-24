from abc import ABC, abstractmethod
from typing import List, Optional
from app.domain.models import CaregiverProfile
from app.schemas.caregiver import CaregiverSearchCriteria


class ICaregiverDiscoveryProvider(ABC):
    @abstractmethod
    async def discover_caregivers(self, criteria: CaregiverSearchCriteria) -> List[CaregiverProfile]:
        """
        Discovers and returns normalized caregiver profiles based on search criteria.
        """
        pass
