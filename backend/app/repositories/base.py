from abc import ABC, abstractmethod
from typing import List, Optional, Dict
from app.domain.models import (
    PatientCase,
    TriageAssessment,
    CaregiverProfile,
    MatchingCampaign,
    CaregiverRequest,
    Booking,
    OutboxMessage,
)
from app.domain.enums import CareCategory, RequestStatus, CampaignStatus


class IPatientCaseRepository(ABC):
    @abstractmethod
    async def create(self, case: PatientCase) -> PatientCase:
        pass

    @abstractmethod
    async def get_by_id(self, case_id: str) -> Optional[PatientCase]:
        pass

    @abstractmethod
    async def update(self, case: PatientCase) -> PatientCase:
        pass

    @abstractmethod
    async def list_all(self, limit: int = 50) -> List[PatientCase]:
        pass


class ITriageAssessmentRepository(ABC):
    @abstractmethod
    async def save(self, assessment: TriageAssessment) -> TriageAssessment:
        pass

    @abstractmethod
    async def get_by_case_id(self, case_id: str) -> Optional[TriageAssessment]:
        pass


class ICaregiverRepository(ABC):
    @abstractmethod
    async def save(self, profile: CaregiverProfile) -> CaregiverProfile:
        pass

    @abstractmethod
    async def get_by_id(self, caregiver_id: str) -> Optional[CaregiverProfile]:
        pass

    @abstractmethod
    async def list_by_care_category(self, category: CareCategory) -> List[CaregiverProfile]:
        pass

    @abstractmethod
    async def list_all(self) -> List[CaregiverProfile]:
        pass


class IMatchingCampaignRepository(ABC):
    @abstractmethod
    async def create(self, campaign: MatchingCampaign) -> MatchingCampaign:
        pass

    @abstractmethod
    async def get_by_id(self, campaign_id: str) -> Optional[MatchingCampaign]:
        pass

    @abstractmethod
    async def get_by_case_id(self, case_id: str) -> Optional[MatchingCampaign]:
        pass

    @abstractmethod
    async def update(self, campaign: MatchingCampaign) -> MatchingCampaign:
        pass

    @abstractmethod
    async def list_all(self, limit: int = 50) -> List[MatchingCampaign]:
        pass


class ICaregiverRequestRepository(ABC):
    @abstractmethod
    async def create(self, request: CaregiverRequest) -> CaregiverRequest:
        pass

    @abstractmethod
    async def get_by_id(self, request_id: str) -> Optional[CaregiverRequest]:
        pass

    @abstractmethod
    async def get_by_campaign_id(self, campaign_id: str) -> List[CaregiverRequest]:
        pass

    @abstractmethod
    async def update(self, request: CaregiverRequest) -> CaregiverRequest:
        pass

    @abstractmethod
    async def list_by_status(self, status: RequestStatus) -> List[CaregiverRequest]:
        pass


class IBookingRepository(ABC):
    @abstractmethod
    async def create(self, booking: Booking) -> Booking:
        pass

    @abstractmethod
    async def get_by_id(self, booking_id: str) -> Optional[Booking]:
        pass

    @abstractmethod
    async def get_by_campaign_id(self, campaign_id: str) -> Optional[Booking]:
        pass

    @abstractmethod
    async def update(self, booking: Booking) -> Booking:
        pass

    @abstractmethod
    async def list_all(self, limit: int = 50) -> List[Booking]:
        pass


class IOutboxRepository(ABC):
    @abstractmethod
    async def create(self, message: OutboxMessage) -> OutboxMessage:
        pass

    @abstractmethod
    async def get_by_id(self, message_id: str) -> Optional[OutboxMessage]:
        pass

    @abstractmethod
    async def list_by_campaign_id(self, campaign_id: str) -> List[OutboxMessage]:
        pass

    @abstractmethod
    async def update(self, message: OutboxMessage) -> OutboxMessage:
        pass

    @abstractmethod
    async def list_all(self, limit: int = 50) -> List[OutboxMessage]:
        pass
