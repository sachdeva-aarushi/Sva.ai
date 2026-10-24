import uuid
from typing import List, Optional
from datetime import datetime, timezone, timedelta

from app.domain.models import (
    MatchingCampaign,
    CaregiverRequest,
    PatientCase,
    MatchCandidate,
    OutboxMessage,
)
from app.domain.enums import (
    CampaignStatus,
    RequestStatus,
    CampaignFailureOutcome,
    MessageIntent,
    CareCategory,
)
from app.repositories.base import (
    IMatchingCampaignRepository,
    ICaregiverRequestRepository,
    IPatientCaseRepository,
    ICaregiverRepository,
)
from app.services.matching_service import MatchingService
from app.services.discovery_service import DiscoveryService
from app.schemas.caregiver import CaregiverSearchCriteria
from app.integrations.messaging.base import IMessagingProvider
from app.core.exceptions import (
    EntityNotFoundException,
    InvalidStateTransitionException,
    EmergencyTriageException,
    DiscoveryException,
)
from app.core.config import settings


class CampaignService:
    def __init__(
        self,
        campaign_repo: IMatchingCampaignRepository,
        request_repo: ICaregiverRequestRepository,
        case_repo: IPatientCaseRepository,
        matching_service: MatchingService,
        discovery_service: DiscoveryService,
        messaging_provider: IMessagingProvider,
        caregiver_repo: ICaregiverRepository,
    ):
        self.campaign_repo = campaign_repo
        self.request_repo = request_repo
        self.case_repo = case_repo
        self.matching_service = matching_service
        self.discovery_service = discovery_service
        self.messaging_provider = messaging_provider
        self.caregiver_repo = caregiver_repo

    async def create_and_start_campaign(
        self,
        case_id: str,
        batch_size: Optional[int] = None,
    ) -> MatchingCampaign:
        case = await self.case_repo.get_by_id(case_id)
        if not case:
            raise EntityNotFoundException("PatientCase", case_id)

        # Ensure no emergency
        triage = await self.matching_service.triage_service.assess_case(case_id)
        if triage.is_emergency:
            raise EmergencyTriageException(
                "Cannot initiate caregiver matching campaign for emergency case. Call 108 immediately."
            )

        camp_id = f"camp_{uuid.uuid4().hex[:12]}"
        now = datetime.now(timezone.utc)
        effective_batch_size = batch_size or settings.CAMPAIGN_DEFAULT_BATCH_SIZE

        campaign = MatchingCampaign(
            id=camp_id,
            case_id=case_id,
            status=CampaignStatus.CREATED,
            failure_outcome=CampaignFailureOutcome.NONE,
            batch_size=effective_batch_size,
            current_batch_index=0,
            ranked_candidates=[],
            contacted_caregiver_ids=[],
            winning_caregiver_id=None,
            booking_id=None,
            created_at=now,
            updated_at=now,
        )
        campaign = await self.campaign_repo.create(campaign)

        # 1. DISCOVERY PHASE
        campaign.status = CampaignStatus.DISCOVERING
        await self.campaign_repo.update(campaign)

        try:
            criteria = CaregiverSearchCriteria(
                care_category=triage.care_category,
                city=case.city,
                latitude=case.latitude,
                longitude=case.longitude,
                max_radius_km=settings.MAX_SERVICE_RADIUS_KM,
                preferred_language=case.preferred_language,
                scheduling_preference=case.scheduling_preference,
            )
            # Ensure index has caregivers for this category
            await self.discovery_service.discover_and_index(criteria)
        except DiscoveryException as e:
            campaign.status = CampaignStatus.DISCOVERY_FAILED
            campaign.failure_outcome = CampaignFailureOutcome.DISCOVERY_FAILURE
            return await self.campaign_repo.update(campaign)

        # 2. RANKING PHASE
        campaign.status = CampaignStatus.RANKING
        await self.campaign_repo.update(campaign)

        ranked = await self.matching_service.get_recommendations(case_id=case_id)
        campaign.ranked_candidates = ranked

        eligible_candidates = [c for c in ranked if c.eligible]
        if not eligible_candidates:
            campaign.status = CampaignStatus.NO_MATCH_FOUND
            campaign.failure_outcome = CampaignFailureOutcome.NO_ELIGIBLE_CAREGIVERS
            return await self.campaign_repo.update(campaign)

        # 3. DISPATCH INITIAL BATCH
        await self._dispatch_batch(campaign, batch_index=0)
        return campaign

    async def _dispatch_batch(self, campaign: MatchingCampaign, batch_index: int) -> None:
        eligible_uncontacted = [
            c for c in campaign.ranked_candidates
            if c.eligible and c.caregiver.id not in campaign.contacted_caregiver_ids
        ]

        if not eligible_uncontacted:
            # Check reasons for exhaustion
            all_requests = await self.request_repo.get_by_campaign_id(campaign.id)
            declined_count = sum(1 for r in all_requests if r.status == RequestStatus.DECLINED)
            expired_count = sum(1 for r in all_requests if r.status == RequestStatus.EXPIRED)

            campaign.status = CampaignStatus.NO_MATCH_FOUND
            if declined_count > 0 and expired_count == 0:
                campaign.failure_outcome = CampaignFailureOutcome.CAREGIVERS_DECLINED
            elif expired_count > 0 and declined_count == 0:
                campaign.failure_outcome = CampaignFailureOutcome.REQUESTS_EXPIRED
            else:
                campaign.failure_outcome = CampaignFailureOutcome.NO_ELIGIBLE_CAREGIVERS

            await self.campaign_repo.update(campaign)
            return

        batch_to_contact = eligible_uncontacted[: campaign.batch_size]
        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(seconds=settings.REQUEST_EXPIRATION_SECONDS)

        for candidate in batch_to_contact:
            cg = candidate.caregiver
            req_id = f"req_{uuid.uuid4().hex[:10]}"
            req = CaregiverRequest(
                id=req_id,
                campaign_id=campaign.id,
                caregiver_id=cg.id,
                caregiver_name=cg.name,
                status=RequestStatus.PENDING,
                batch_index=batch_index,
                created_at=now,
                expires_at=expires_at,
            )
            await self.request_repo.create(req)
            campaign.contacted_caregiver_ids.append(cg.id)

            # Queue WhatsApp inquiry message via messaging provider
            inquiry_text = (
                f"Namaste {cg.name}, sva.ai has an urgent care request near {candidate.distance_km:.1f} km from your location. "
                f"Service: {cg.care_category.value}. Respond ACCEPT to claim or DECLINE."
            )
            await self.messaging_provider.send_message(
                recipient=cg.id,
                content=inquiry_text,
                intent=MessageIntent.AVAILABILITY_INQUIRY,
                campaign_id=campaign.id,
                simulate_delivery=True,
            )

        campaign.current_batch_index = batch_index
        campaign.status = CampaignStatus.AWAITING_RESPONSES
        await self.campaign_repo.update(campaign)

    async def progress_campaign(self, campaign_id: str) -> MatchingCampaign:
        """
        Evaluates active requests. If all expired or declined and not booked,
        automatically progresses to next batch.
        """
        campaign = await self.campaign_repo.get_by_id(campaign_id)
        if not campaign:
            raise EntityNotFoundException("MatchingCampaign", campaign_id)

        if campaign.status in [CampaignStatus.BOOKED, CampaignStatus.CANCELLED, CampaignStatus.NO_MATCH_FOUND]:
            return campaign

        requests = await self.request_repo.get_by_campaign_id(campaign_id)
        now = datetime.now(timezone.utc)

        # 1. Auto-expire pending requests whose expiration deadline has passed
        for req in requests:
            if req.status == RequestStatus.PENDING and now > req.expires_at:
                req.status = RequestStatus.EXPIRED
                await self.request_repo.update(req)

        # Reload updated requests
        requests = await self.request_repo.get_by_campaign_id(campaign_id)
        has_pending = any(r.status == RequestStatus.PENDING for r in requests)

        if not has_pending and campaign.status == CampaignStatus.AWAITING_RESPONSES:
            # Current batch is exhausted, retry with next batch
            campaign.status = CampaignStatus.RETRYING
            await self.campaign_repo.update(campaign)
            await self._dispatch_batch(campaign, batch_index=campaign.current_batch_index + 1)

        return await self.campaign_repo.get_by_id(campaign_id)

    async def pause_campaign(self, campaign_id: str) -> MatchingCampaign:
        campaign = await self.campaign_repo.get_by_id(campaign_id)
        if not campaign:
            raise EntityNotFoundException("MatchingCampaign", campaign_id)

        if campaign.status not in [CampaignStatus.AWAITING_RESPONSES, CampaignStatus.RETRYING]:
            raise InvalidStateTransitionException(
                current_state=campaign.status.value,
                attempted_state=CampaignStatus.PAUSED.value,
                reason="Only actively responding or retrying campaigns can be paused."
            )

        campaign.status = CampaignStatus.PAUSED
        return await self.campaign_repo.update(campaign)

    async def resume_campaign(self, campaign_id: str) -> MatchingCampaign:
        campaign = await self.campaign_repo.get_by_id(campaign_id)
        if not campaign:
            raise EntityNotFoundException("MatchingCampaign", campaign_id)

        if campaign.status != CampaignStatus.PAUSED:
            raise InvalidStateTransitionException(
                current_state=campaign.status.value,
                attempted_state=CampaignStatus.AWAITING_RESPONSES.value,
                reason="Only paused campaigns can be resumed."
            )

        campaign.status = CampaignStatus.AWAITING_RESPONSES
        return await self.campaign_repo.update(campaign)

    async def cancel_campaign(self, campaign_id: str, reason: str = "User cancelled") -> MatchingCampaign:
        campaign = await self.campaign_repo.get_by_id(campaign_id)
        if not campaign:
            raise EntityNotFoundException("MatchingCampaign", campaign_id)

        if campaign.status in [CampaignStatus.BOOKED, CampaignStatus.CANCELLED]:
            raise InvalidStateTransitionException(
                current_state=campaign.status.value,
                attempted_state=CampaignStatus.CANCELLED.value,
                reason="Cannot cancel an already completed, booked, or cancelled campaign."
            )

        campaign.status = CampaignStatus.CANCELLED
        await self.campaign_repo.update(campaign)

        # Mark all pending requests as WITHDRAWN and queue withdrawal notices
        requests = await self.request_repo.get_by_campaign_id(campaign_id)
        for req in requests:
            if req.status == RequestStatus.PENDING:
                req.status = RequestStatus.WITHDRAWN
                await self.request_repo.update(req)
                await self.messaging_provider.send_message(
                    recipient=req.caregiver_id,
                    content="The care request has been cancelled by the patient.",
                    intent=MessageIntent.WITHDRAWAL_NOTICE,
                    campaign_id=campaign_id,
                )

        return campaign
