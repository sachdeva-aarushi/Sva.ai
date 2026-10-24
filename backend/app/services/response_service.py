from datetime import datetime, timezone
from typing import Optional, Tuple

from app.domain.models import CaregiverRequest, Booking
from app.domain.enums import RequestStatus, CampaignStatus
from app.repositories.base import ICaregiverRequestRepository, IMatchingCampaignRepository
from app.services.booking_service import BookingService
from app.services.campaign_service import CampaignService
from app.core.exceptions import (
    EntityNotFoundException,
    InvalidStateTransitionException,
    ValidationException,
)


class CaregiverResponseService:
    def __init__(
        self,
        request_repo: ICaregiverRequestRepository,
        campaign_repo: IMatchingCampaignRepository,
        booking_service: BookingService,
        campaign_service: CampaignService,
    ):
        self.request_repo = request_repo
        self.campaign_repo = campaign_repo
        self.booking_service = booking_service
        self.campaign_service = campaign_service

    async def process_response(
        self,
        request_id: str,
        action: str,
        notes: Optional[str] = None,
    ) -> Tuple[CaregiverRequest, Optional[Booking]]:
        """
        Processes caregiver response through provider-neutral interface.
        Actions supported: 'ACCEPT', 'DECLINE'.
        """
        req = await self.request_repo.get_by_id(request_id)
        if not req:
            raise EntityNotFoundException("CaregiverRequest", request_id)

        campaign = await self.campaign_repo.get_by_id(req.campaign_id)
        if not campaign:
            raise EntityNotFoundException("MatchingCampaign", req.campaign_id)

        clean_action = action.strip().upper()
        if clean_action not in ["ACCEPT", "DECLINE"]:
            raise ValidationException(f"Unsupported action '{action}'. Must be 'ACCEPT' or 'DECLINE'.")

        now = datetime.now(timezone.utc)
        if now > req.expires_at:
            req.status = RequestStatus.EXPIRED
            await self.request_repo.update(req)
            raise InvalidStateTransitionException(
                current_state=RequestStatus.EXPIRED.value,
                attempted_state=clean_action,
                reason="Caregiver response deadline has passed."
            )

        if req.status != RequestStatus.PENDING:
            raise InvalidStateTransitionException(
                current_state=req.status.value,
                attempted_state=clean_action,
                reason="Request is not in PENDING state."
            )

        if clean_action == "ACCEPT":
            # Delegate to atomic booking claim
            booking = await self.booking_service.claim_and_book(
                campaign_id=campaign.id,
                request_id=req.id,
                caregiver_id=req.caregiver_id,
            )
            updated_req = await self.request_repo.get_by_id(request_id)
            return updated_req, booking

        elif clean_action == "DECLINE":
            req.status = RequestStatus.DECLINED
            req.responded_at = now
            req.response_notes = notes or "Caregiver declined availability"
            updated_req = await self.request_repo.update(req)

            # Check if this batch is now exhausted and requires progressing to next batch
            await self.campaign_service.progress_campaign(campaign.id)
            return updated_req, None
