from typing import Generator
from functools import lru_cache

from app.repositories.in_memory import (
    InMemoryPatientCaseRepository,
    InMemoryTriageAssessmentRepository,
    InMemoryCaregiverRepository,
    InMemoryMatchingCampaignRepository,
    InMemoryCaregiverRequestRepository,
    InMemoryBookingRepository,
    InMemoryOutboxRepository,
)
from app.integrations.ai.fallback_extractor import DeterministicSymptomExtractor
from app.integrations.discovery.mock_provider import MockCaregiverDiscoveryProvider
from app.integrations.messaging.mock_provider import MockMessagingProvider
from app.services.intake_service import IntakeService
from app.services.triage_service import TriageService
from app.services.discovery_service import DiscoveryService
from app.services.matching_service import MatchingService
from app.services.campaign_service import CampaignService
from app.services.response_service import CaregiverResponseService
from app.services.booking_service import BookingService


class Container:
    def __init__(self):
        # Repositories (In-Memory singletons for development)
        self.case_repo = InMemoryPatientCaseRepository()
        self.triage_repo = InMemoryTriageAssessmentRepository()
        self.caregiver_repo = InMemoryCaregiverRepository()
        self.campaign_repo = InMemoryMatchingCampaignRepository()
        self.request_repo = InMemoryCaregiverRequestRepository()
        self.booking_repo = InMemoryBookingRepository()
        self.outbox_repo = InMemoryOutboxRepository()

        # External Integration Providers
        self.symptom_extractor = DeterministicSymptomExtractor()
        self.discovery_provider = MockCaregiverDiscoveryProvider()
        self.messaging_provider = MockMessagingProvider(outbox_repo=self.outbox_repo)

        # Domain Services
        self.intake_service = IntakeService(
            case_repo=self.case_repo,
            symptom_extractor=self.symptom_extractor,
        )
        self.triage_service = TriageService(
            triage_repo=self.triage_repo,
            case_repo=self.case_repo,
        )
        self.discovery_service = DiscoveryService(
            discovery_provider=self.discovery_provider,
            caregiver_repo=self.caregiver_repo,
        )
        self.matching_service = MatchingService(
            case_repo=self.case_repo,
            triage_service=self.triage_service,
            caregiver_repo=self.caregiver_repo,
        )
        self.campaign_service = CampaignService(
            campaign_repo=self.campaign_repo,
            request_repo=self.request_repo,
            case_repo=self.case_repo,
            matching_service=self.matching_service,
            discovery_service=self.discovery_service,
            messaging_provider=self.messaging_provider,
            caregiver_repo=self.caregiver_repo,
        )
        self.booking_service = BookingService(
            booking_repo=self.booking_repo,
            campaign_repo=self.campaign_repo,
            request_repo=self.request_repo,
            case_repo=self.case_repo,
            messaging_provider=self.messaging_provider,
        )
        self.response_service = CaregiverResponseService(
            request_repo=self.request_repo,
            campaign_repo=self.campaign_repo,
            booking_service=self.booking_service,
            campaign_service=self.campaign_service,
        )

        # Preload initial mock fixtures into caregiver repo
        for profile in MockCaregiverDiscoveryProvider.MOCK_FIXTURES:
            self.caregiver_repo._caregivers[profile.id] = profile.model_copy(deep=True)


container = Container()


def get_container() -> Container:
    return container


def get_intake_service() -> IntakeService:
    return container.intake_service


def get_triage_service() -> TriageService:
    return container.triage_service


def get_matching_service() -> MatchingService:
    return container.matching_service


def get_campaign_service() -> CampaignService:
    return container.campaign_service


def get_response_service() -> CaregiverResponseService:
    return container.response_service


def get_booking_service() -> BookingService:
    return container.booking_service


def get_request_repo():
    return container.request_repo


def get_outbox_repo():
    return container.outbox_repo
