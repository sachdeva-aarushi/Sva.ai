from app.repositories.base import (
    IPatientCaseRepository,
    ITriageAssessmentRepository,
    ICaregiverRepository,
    IMatchingCampaignRepository,
    ICaregiverRequestRepository,
    IBookingRepository,
    IOutboxRepository,
)
from app.repositories.in_memory import (
    InMemoryPatientCaseRepository,
    InMemoryTriageAssessmentRepository,
    InMemoryCaregiverRepository,
    InMemoryMatchingCampaignRepository,
    InMemoryCaregiverRequestRepository,
    InMemoryBookingRepository,
    InMemoryOutboxRepository,
)

__all__ = [
    "IPatientCaseRepository",
    "ITriageAssessmentRepository",
    "ICaregiverRepository",
    "IMatchingCampaignRepository",
    "ICaregiverRequestRepository",
    "IBookingRepository",
    "IOutboxRepository",
    "InMemoryPatientCaseRepository",
    "InMemoryTriageAssessmentRepository",
    "InMemoryCaregiverRepository",
    "InMemoryMatchingCampaignRepository",
    "InMemoryCaregiverRequestRepository",
    "InMemoryBookingRepository",
    "InMemoryOutboxRepository",
]
