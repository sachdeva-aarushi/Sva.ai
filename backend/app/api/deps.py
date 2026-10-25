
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
import os
from typing import Optional

from app.services.booking_service import BookingService


class Container:
    def __init__(self, backend: Optional[str] = None, supabase_client=None):
        self.backend = (backend or os.getenv("REPOSITORY_BACKEND", "memory")).lower().strip()
        self.supabase_client = supabase_client

        if self.backend == "supabase":
            from app.repositories.supabase_repo import (
                SupabasePatientCaseRepository,
                SupabaseTriageAssessmentRepository,
                SupabaseCaregiverRepository,
                SupabaseMatchingCampaignRepository,
                SupabaseCaregiverRequestRepository,
                SupabaseBookingRepository,
                SupabaseOutboxRepository,
            )
            client = self.supabase_client
            self.case_repo = SupabasePatientCaseRepository(client=client)
            self.triage_repo = SupabaseTriageAssessmentRepository(client=client)
            self.caregiver_repo = SupabaseCaregiverRepository(client=client)
            self.campaign_repo = SupabaseMatchingCampaignRepository(client=client)
            self.request_repo = SupabaseCaregiverRequestRepository(client=client)
            self.booking_repo = SupabaseBookingRepository(client=client)
            self.outbox_repo = SupabaseOutboxRepository(client=client)

            if self.supabase_client is not None:
                for profile in MockCaregiverDiscoveryProvider.MOCK_FIXTURES:
                    self.supabase_client.table("caregivers").upsert(profile.model_dump(mode="json")).execute()
        else:
            self.case_repo = InMemoryPatientCaseRepository()
            self.triage_repo = InMemoryTriageAssessmentRepository()
            self.caregiver_repo = InMemoryCaregiverRepository()
            self.campaign_repo = InMemoryMatchingCampaignRepository()
            self.request_repo = InMemoryCaregiverRequestRepository()
            self.booking_repo = InMemoryBookingRepository()
            self.outbox_repo = InMemoryOutboxRepository()

            # Preload initial mock fixtures into in-memory caregiver repo
            for profile in MockCaregiverDiscoveryProvider.MOCK_FIXTURES:
                self.caregiver_repo._caregivers[profile.id] = profile.model_copy(deep=True)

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
        use_fake_providers = os.getenv("DEMO_FAKE_PROVIDERS", "false").lower() in ("true", "1", "yes")

        # Emergency Providers
        if os.getenv("TWILIO_ACCOUNT_SID") and self.backend == "supabase" and not use_fake_providers:
            from app.integrations.telephony.twilio_provider import TwilioTelephony
            self.telephony_provider = TwilioTelephony()
        else:
            from app.integrations.telephony.fake_provider import FakeTelephonyProvider
            self.telephony_provider = FakeTelephonyProvider()

        if use_fake_providers:
            from app.integrations.messaging.fake_provider import FakeMessagingProvider
            self.emergency_messaging_provider = FakeMessagingProvider()
        elif os.getenv("GREEN_API_INSTANCE_ID") or os.getenv("GREEN_API_INSTANCE"):
            from app.integrations.messaging.greenapi_provider import GreenApiMessaging
            self.emergency_messaging_provider = GreenApiMessaging()
        elif os.getenv("TWILIO_ACCOUNT_SID") and self.backend == "supabase":
            from app.integrations.messaging.twilio_wa_provider import TwilioWhatsAppMessaging
            self.emergency_messaging_provider = TwilioWhatsAppMessaging()
        else:
            from app.integrations.messaging.fake_provider import FakeMessagingProvider
            self.emergency_messaging_provider = FakeMessagingProvider()

        from app.integrations.push.fake_provider import FakePushProvider
        self.push_provider = FakePushProvider()

        from app.services.emergency_service import EmergencyService
        self.emergency_service = EmergencyService(
            telephony_provider=self.telephony_provider,
            messaging_provider=self.emergency_messaging_provider,
            push_provider=self.push_provider,
            supabase_client=self.supabase_client,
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

        from app.agents.orchestrator import Orchestrator
        self.orchestrator = Orchestrator(
            emergency_service=self.emergency_service,
            matching_service=self.matching_service,
            supabase_client=self.supabase_client,
        )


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


def get_emergency_service():
    return container.emergency_service
