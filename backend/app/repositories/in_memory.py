import asyncio
from typing import List, Optional, Dict
from datetime import datetime, timezone

from app.domain.models import (
    PatientCase,
    TriageAssessment,
    CaregiverProfile,
    MatchingCampaign,
    CaregiverRequest,
    Booking,
    OutboxMessage,
)
from app.domain.enums import CareCategory, RequestStatus
from app.repositories.base import (
    IPatientCaseRepository,
    ITriageAssessmentRepository,
    ICaregiverRepository,
    IMatchingCampaignRepository,
    ICaregiverRequestRepository,
    IBookingRepository,
    IOutboxRepository,
)


class InMemoryPatientCaseRepository(IPatientCaseRepository):
    def __init__(self):
        self._cases: Dict[str, PatientCase] = {}
        self._lock = asyncio.Lock()

    async def create(self, case: PatientCase) -> PatientCase:
        async with self._lock:
            self._cases[case.id] = case.model_copy(deep=True)
            return self._cases[case.id].model_copy(deep=True)

    async def get_by_id(self, case_id: str) -> Optional[PatientCase]:
        async with self._lock:
            case = self._cases.get(case_id)
            return case.model_copy(deep=True) if case else None

    async def update(self, case: PatientCase) -> PatientCase:
        async with self._lock:
            case.updated_at = datetime.now(timezone.utc)
            self._cases[case.id] = case.model_copy(deep=True)
            return self._cases[case.id].model_copy(deep=True)

    async def list_all(self, limit: int = 50) -> List[PatientCase]:
        async with self._lock:
            items = list(self._cases.values())[-limit:]
            return [i.model_copy(deep=True) for i in reversed(items)]


class InMemoryTriageAssessmentRepository(ITriageAssessmentRepository):
    def __init__(self):
        self._assessments: Dict[str, TriageAssessment] = {}  # keyed by case_id
        self._lock = asyncio.Lock()

    async def save(self, assessment: TriageAssessment) -> TriageAssessment:
        async with self._lock:
            self._assessments[assessment.case_id] = assessment.model_copy(deep=True)
            return self._assessments[assessment.case_id].model_copy(deep=True)

    async def create(self, assessment: TriageAssessment) -> TriageAssessment:
        return await self.save(assessment)

    async def get_by_case_id(self, case_id: str) -> Optional[TriageAssessment]:
        async with self._lock:
            item = self._assessments.get(case_id)
            return item.model_copy(deep=True) if item else None


class InMemoryCaregiverRepository(ICaregiverRepository):
    def __init__(self):
        self._caregivers: Dict[str, CaregiverProfile] = {}
        self._lock = asyncio.Lock()

    async def save(self, profile: CaregiverProfile) -> CaregiverProfile:
        async with self._lock:
            self._caregivers[profile.id] = profile.model_copy(deep=True)
            return self._caregivers[profile.id].model_copy(deep=True)

    async def create(self, profile: CaregiverProfile) -> CaregiverProfile:
        return await self.save(profile)

    async def update(self, profile: CaregiverProfile) -> CaregiverProfile:
        return await self.save(profile)

    async def get_by_id(self, caregiver_id: str) -> Optional[CaregiverProfile]:
        async with self._lock:
            item = self._caregivers.get(caregiver_id)
            return item.model_copy(deep=True) if item else None

    async def list_by_care_category(self, category: CareCategory) -> List[CaregiverProfile]:
        async with self._lock:
            results = [
                c.model_copy(deep=True)
                for c in self._caregivers.values()
                if c.care_category == category
            ]
            return results

    async def list_all(self) -> List[CaregiverProfile]:
        async with self._lock:
            return [c.model_copy(deep=True) for c in self._caregivers.values()]

    async def list_verified(self) -> List[CaregiverProfile]:
        async with self._lock:
            return [
                c.model_copy(deep=True)
                for c in self._caregivers.values()
                if str(getattr(getattr(c, "verification_status", None), "value", getattr(c, "verification_status", ""))).lower() == "verified"
            ]


class InMemoryMatchingCampaignRepository(IMatchingCampaignRepository):
    def __init__(self):
        self._campaigns: Dict[str, MatchingCampaign] = {}
        self._lock = asyncio.Lock()

    async def create(self, campaign: MatchingCampaign) -> MatchingCampaign:
        async with self._lock:
            self._campaigns[campaign.id] = campaign.model_copy(deep=True)
            return self._campaigns[campaign.id].model_copy(deep=True)

    async def get_by_id(self, campaign_id: str) -> Optional[MatchingCampaign]:
        async with self._lock:
            item = self._campaigns.get(campaign_id)
            return item.model_copy(deep=True) if item else None

    async def get_by_case_id(self, case_id: str) -> Optional[MatchingCampaign]:
        async with self._lock:
            for c in self._campaigns.values():
                if c.case_id == case_id:
                    return c.model_copy(deep=True)
            return None

    async def update(self, campaign: MatchingCampaign) -> MatchingCampaign:
        async with self._lock:
            campaign.updated_at = datetime.now(timezone.utc)
            self._campaigns[campaign.id] = campaign.model_copy(deep=True)
            return self._campaigns[campaign.id].model_copy(deep=True)

    async def list_all(self, limit: int = 50) -> List[MatchingCampaign]:
        async with self._lock:
            items = list(self._campaigns.values())[-limit:]
            return [i.model_copy(deep=True) for i in reversed(items)]


class InMemoryCaregiverRequestRepository(ICaregiverRequestRepository):
    def __init__(self):
        self._requests: Dict[str, CaregiverRequest] = {}
        self._lock = asyncio.Lock()

    async def create(self, request: CaregiverRequest) -> CaregiverRequest:
        async with self._lock:
            self._requests[request.id] = request.model_copy(deep=True)
            return self._requests[request.id].model_copy(deep=True)

    async def get_by_id(self, request_id: str) -> Optional[CaregiverRequest]:
        async with self._lock:
            item = self._requests.get(request_id)
            return item.model_copy(deep=True) if item else None

    async def get_by_campaign_id(self, campaign_id: str) -> List[CaregiverRequest]:
        async with self._lock:
            return [
                r.model_copy(deep=True)
                for r in self._requests.values()
                if r.campaign_id == campaign_id
            ]

    async def update(self, request: CaregiverRequest) -> CaregiverRequest:
        async with self._lock:
            self._requests[request.id] = request.model_copy(deep=True)
            return self._requests[request.id].model_copy(deep=True)

    async def list_by_status(self, status: RequestStatus) -> List[CaregiverRequest]:
        async with self._lock:
            return [
                r.model_copy(deep=True)
                for r in self._requests.values()
                if r.status == status
            ]


class InMemoryBookingRepository(IBookingRepository):
    def __init__(self):
        self._bookings: Dict[str, Booking] = {}
        self._lock = asyncio.Lock()

    async def create(self, booking: Booking) -> Booking:
        async with self._lock:
            self._bookings[booking.id] = booking.model_copy(deep=True)
            return self._bookings[booking.id].model_copy(deep=True)

    async def get_by_id(self, booking_id: str) -> Optional[Booking]:
        async with self._lock:
            item = self._bookings.get(booking_id)
            return item.model_copy(deep=True) if item else None

    async def get_by_campaign_id(self, campaign_id: str) -> Optional[Booking]:
        async with self._lock:
            for b in self._bookings.values():
                if b.campaign_id == campaign_id:
                    return b.model_copy(deep=True)
            return None

    async def update(self, booking: Booking) -> Booking:
        async with self._lock:
            self._bookings[booking.id] = booking.model_copy(deep=True)
            return self._bookings[booking.id].model_copy(deep=True)

    async def list_all(self, limit: int = 50) -> List[Booking]:
        async with self._lock:
            items = list(self._bookings.values())[-limit:]
            return [i.model_copy(deep=True) for i in reversed(items)]


class InMemoryOutboxRepository(IOutboxRepository):
    def __init__(self):
        self._messages: Dict[str, OutboxMessage] = {}
        self._lock = asyncio.Lock()

    async def create(self, message: OutboxMessage) -> OutboxMessage:
        async with self._lock:
            self._messages[message.id] = message.model_copy(deep=True)
            return self._messages[message.id].model_copy(deep=True)

    async def get_by_id(self, message_id: str) -> Optional[OutboxMessage]:
        async with self._lock:
            item = self._messages.get(message_id)
            return item.model_copy(deep=True) if item else None

    async def list_by_campaign_id(self, campaign_id: str) -> List[OutboxMessage]:
        async with self._lock:
            return [
                m.model_copy(deep=True)
                for m in self._messages.values()
                if m.campaign_id == campaign_id
            ]

    async def update(self, message: OutboxMessage) -> OutboxMessage:
        async with self._lock:
            message.updated_at = datetime.now(timezone.utc)
            self._messages[message.id] = message.model_copy(deep=True)
            return self._messages[message.id].model_copy(deep=True)

    async def list_all(self, limit: int = 50) -> List[OutboxMessage]:
        async with self._lock:
            items = list(self._messages.values())[-limit:]
            return [i.model_copy(deep=True) for i in reversed(items)]
