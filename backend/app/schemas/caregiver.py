from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field

from app.domain.enums import CareCategory, VerificationStatus


class CaregiverProfileResponse(BaseModel):
    id: str
    name: str
    care_category: CareCategory
    skills: List[str]
    qualifications: List[str]
    verification_status: VerificationStatus
    languages: List[str]
    latitude: float
    longitude: float
    address: str
    rating: float
    total_visits: int
    available_slots: List[str]
    source_url: Optional[str] = None
    discovery_timestamp: datetime
    provenance: str


class CaregiverSearchCriteria(BaseModel):
    care_category: CareCategory
    city: Optional[str] = "Delhi"
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    max_radius_km: Optional[float] = 30.0
    preferred_language: Optional[str] = None
    scheduling_preference: Optional[str] = None
