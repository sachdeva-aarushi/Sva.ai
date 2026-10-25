"""
Supabase implementations of sva.ai repository interfaces.
Persists domain entities to Supabase PostgreSQL tables.
"""
from typing import List, Optional
from datetime import datetime, timezone

from app.db.supabase_client import get_supabase_client
from app.repositories.base import (
    IPatientCaseRepository,
    ITriageAssessmentRepository,
    ICaregiverRepository,
    IMatchingCampaignRepository,
    ICaregiverRequestRepository,
    IBookingRepository,
    IOutboxRepository,
)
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


class BaseSupabaseRepository:
    def __init__(self, client=None):
        self._client = client

    @property
    def client(self):
        if self._client is not None:
            return self._client
        return get_supabase_client()


class SupabasePatientCaseRepository(BaseSupabaseRepository, IPatientCaseRepository):
    table_name = "patient_cases"

    async def create(self, case: PatientCase) -> PatientCase:
        data = case.model_dump(mode="json")
        res = self.client.table(self.table_name).insert(data).execute()
        if res.data:
            return PatientCase.model_validate(res.data[0])
        return case

    async def get_by_id(self, case_id: str) -> Optional[PatientCase]:
        res = self.client.table(self.table_name).select("*").eq("id", case_id).execute()
        if res.data and len(res.data) > 0:
            return PatientCase.model_validate(res.data[0])
        return None

    async def update(self, case: PatientCase) -> PatientCase:
        case.updated_at = datetime.now(timezone.utc)
        data = case.model_dump(mode="json")
        res = self.client.table(self.table_name).update(data).eq("id", case.id).execute()
        if res.data:
            return PatientCase.model_validate(res.data[0])
        return case

    async def list_all(self, limit: int = 50) -> List[PatientCase]:
        res = self.client.table(self.table_name).select("*").limit(limit).execute()
        return [PatientCase.model_validate(row) for row in (res.data or [])]


class SupabaseTriageAssessmentRepository(BaseSupabaseRepository, ITriageAssessmentRepository):
    table_name = "triage_assessments"

    async def save(self, assessment: TriageAssessment) -> TriageAssessment:
        data = assessment.model_dump(mode="json")
        res = self.client.table(self.table_name).insert(data).execute()
        if res.data:
            return TriageAssessment.model_validate(res.data[0])
        return assessment

    async def create(self, assessment: TriageAssessment) -> TriageAssessment:
        return await self.save(assessment)

    async def get_by_case_id(self, case_id: str) -> Optional[TriageAssessment]:
        res = self.client.table(self.table_name).select("*").eq("case_id", case_id).execute()
        if res.data and len(res.data) > 0:
            return TriageAssessment.model_validate(res.data[0])
        return None


class SupabaseCaregiverRepository(BaseSupabaseRepository, ICaregiverRepository):
    table_name = "caregivers"

    async def save(self, profile: CaregiverProfile) -> CaregiverProfile:
        data = profile.model_dump(mode="json")
        res = self.client.table(self.table_name).upsert(data).execute()
        if res.data:
            return CaregiverProfile.model_validate(res.data[0])
        return profile

    async def create(self, profile: CaregiverProfile) -> CaregiverProfile:
        return await self.save(profile)

    async def update(self, profile: CaregiverProfile) -> CaregiverProfile:
        return await self.save(profile)

    async def get_by_id(self, caregiver_id: str) -> Optional[CaregiverProfile]:
        res = self.client.table(self.table_name).select("*").eq("id", caregiver_id).execute()
        if res.data and len(res.data) > 0:
            return CaregiverProfile.model_validate(res.data[0])
        return None

    async def list_by_care_category(self, category: CareCategory) -> List[CaregiverProfile]:
        res = self.client.table(self.table_name).select("*").eq("care_category", category.value).execute()
        return [CaregiverProfile.model_validate(row) for row in (res.data or [])]

    async def list_all(self) -> List[CaregiverProfile]:
        res = self.client.table(self.table_name).select("*").execute()
        return [CaregiverProfile.model_validate(row) for row in (res.data or [])]

    async def list_verified(self) -> List[CaregiverProfile]:
        res = self.client.table(self.table_name).select("*").in_("verification_status", ["VERIFIED", "verified"]).execute()
        return [CaregiverProfile.model_validate(row) for row in (res.data or [])]


class SupabaseMatchingCampaignRepository(BaseSupabaseRepository, IMatchingCampaignRepository):
    table_name = "matching_campaigns"

    async def create(self, campaign: MatchingCampaign) -> MatchingCampaign:
        data = campaign.model_dump(mode="json")
        res = self.client.table(self.table_name).insert(data).execute()
        if res.data:
            return MatchingCampaign.model_validate(res.data[0])
        return campaign

    async def get_by_id(self, campaign_id: str) -> Optional[MatchingCampaign]:
        res = self.client.table(self.table_name).select("*").eq("id", campaign_id).execute()
        if res.data and len(res.data) > 0:
            return MatchingCampaign.model_validate(res.data[0])
        return None

    async def get_by_case_id(self, case_id: str) -> Optional[MatchingCampaign]:
        res = self.client.table(self.table_name).select("*").eq("case_id", case_id).execute()
        if res.data and len(res.data) > 0:
            return MatchingCampaign.model_validate(res.data[0])
        return None

    async def update(self, campaign: MatchingCampaign) -> MatchingCampaign:
        campaign.updated_at = datetime.now(timezone.utc)
        data = campaign.model_dump(mode="json")
        res = self.client.table(self.table_name).update(data).eq("id", campaign.id).execute()
        if res.data:
            return MatchingCampaign.model_validate(res.data[0])
        return campaign

    async def list_all(self, limit: int = 50) -> List[MatchingCampaign]:
        res = self.client.table(self.table_name).select("*").limit(limit).execute()
        return [MatchingCampaign.model_validate(row) for row in (res.data or [])]


class SupabaseCaregiverRequestRepository(BaseSupabaseRepository, ICaregiverRequestRepository):
    table_name = "availability_requests"

    async def create(self, request: CaregiverRequest) -> CaregiverRequest:
        data = request.model_dump(mode="json")
        res = self.client.table(self.table_name).insert(data).execute()
        if res.data:
            return CaregiverRequest.model_validate(res.data[0])
        return request

    async def get_by_id(self, request_id: str) -> Optional[CaregiverRequest]:
        res = self.client.table(self.table_name).select("*").eq("id", request_id).execute()
        if res.data and len(res.data) > 0:
            return CaregiverRequest.model_validate(res.data[0])
        return None

    async def get_by_campaign_id(self, campaign_id: str) -> List[CaregiverRequest]:
        res = self.client.table(self.table_name).select("*").eq("campaign_id", campaign_id).execute()
        return [CaregiverRequest.model_validate(row) for row in (res.data or [])]

    async def update(self, request: CaregiverRequest) -> CaregiverRequest:
        data = request.model_dump(mode="json")
        res = self.client.table(self.table_name).update(data).eq("id", request.id).execute()
        if res.data:
            return CaregiverRequest.model_validate(res.data[0])
        return request

    async def list_by_status(self, status: RequestStatus) -> List[CaregiverRequest]:
        res = self.client.table(self.table_name).select("*").eq("status", status.value).execute()
        return [CaregiverRequest.model_validate(row) for row in (res.data or [])]


class SupabaseBookingRepository(BaseSupabaseRepository, IBookingRepository):
    table_name = "bookings"

    async def create(self, booking: Booking) -> Booking:
        data = booking.model_dump(mode="json")
        res = self.client.table(self.table_name).insert(data).execute()
        if res.data:
            return Booking.model_validate(res.data[0])
        return booking

    async def get_by_id(self, booking_id: str) -> Optional[Booking]:
        res = self.client.table(self.table_name).select("*").eq("id", booking_id).execute()
        if res.data and len(res.data) > 0:
            return Booking.model_validate(res.data[0])
        return None

    async def get_by_campaign_id(self, campaign_id: str) -> Optional[Booking]:
        res = self.client.table(self.table_name).select("*").eq("campaign_id", campaign_id).execute()
        if res.data and len(res.data) > 0:
            return Booking.model_validate(res.data[0])
        return None

    async def update(self, booking: Booking) -> Booking:
        data = booking.model_dump(mode="json")
        res = self.client.table(self.table_name).update(data).eq("id", booking.id).execute()
        if res.data:
            return Booking.model_validate(res.data[0])
        return booking

    async def list_all(self, limit: int = 50) -> List[Booking]:
        res = self.client.table(self.table_name).select("*").limit(limit).execute()
        return [Booking.model_validate(row) for row in (res.data or [])]


class SupabaseOutboxRepository(BaseSupabaseRepository, IOutboxRepository):
    table_name = "outbox"

    async def create(self, message: OutboxMessage) -> OutboxMessage:
        data = message.model_dump(mode="json")
        res = self.client.table(self.table_name).insert(data).execute()
        if res.data:
            return OutboxMessage.model_validate(res.data[0])
        return message

    async def get_by_id(self, message_id: str) -> Optional[OutboxMessage]:
        res = self.client.table(self.table_name).select("*").eq("id", message_id).execute()
        if res.data and len(res.data) > 0:
            return OutboxMessage.model_validate(res.data[0])
        return None

    async def list_by_campaign_id(self, campaign_id: str) -> List[OutboxMessage]:
        res = self.client.table(self.table_name).select("*").eq("campaign_id", campaign_id).execute()
        return [OutboxMessage.model_validate(row) for row in (res.data or [])]

    async def update(self, message: OutboxMessage) -> OutboxMessage:
        message.updated_at = datetime.now(timezone.utc)
        data = message.model_dump(mode="json")
        res = self.client.table(self.table_name).update(data).eq("id", message.id).execute()
        if res.data:
            return OutboxMessage.model_validate(res.data[0])
        return message

    async def list_all(self, limit: int = 50) -> List[OutboxMessage]:
        res = self.client.table(self.table_name).select("*").limit(limit).execute()
        return [OutboxMessage.model_validate(row) for row in (res.data or [])]
