import uuid
import asyncio
from typing import Optional, List
from datetime import datetime, timezone

from app.domain.models import Booking, MatchingCampaign, CaregiverRequest, PatientCase
from app.domain.enums import BookingStatus, CampaignStatus, RequestStatus, MessageIntent
from app.repositories.base import (
    IBookingRepository,
    IMatchingCampaignRepository,
    ICaregiverRequestRepository,
    IPatientCaseRepository,
)
from app.integrations.messaging.base import IMessagingProvider
from app.core.exceptions import (
    EntityNotFoundException,
    ConcurrencyConflictException,
    InvalidStateTransitionException,
)


class BookingService:
    """
    Manages booking creation with atomic concurrency synchronization.
    Prevents duplicate bookings and orchestrates withdrawal of competing requests.
    """

    def __init__(
        self,
        booking_repo: IBookingRepository,
        campaign_repo: IMatchingCampaignRepository,
        request_repo: ICaregiverRequestRepository,
        case_repo: IPatientCaseRepository,
        messaging_provider: IMessagingProvider,
    ):
        self.booking_repo = booking_repo
        self.campaign_repo = campaign_repo
        self.request_repo = request_repo
        self.case_repo = case_repo
        self.messaging_provider = messaging_provider
        self._booking_lock = asyncio.Lock()

    async def claim_and_book(
        self,
        campaign_id: str,
        request_id: str,
        caregiver_id: str,
    ) -> Booking:
        """
        Atomic claim of the winning caregiver.
        Guarantees that exactly one caregiver can win a campaign, even under concurrent acceptances.
        In production, this should map to:
          UPDATE campaigns SET status = 'BOOKED', winning_caregiver_id = :cg_id
          WHERE id = :campaign_id AND winning_caregiver_id IS NULL;
        """
        async with self._booking_lock:
            campaign = await self.campaign_repo.get_by_id(campaign_id)
            if not campaign:
                raise EntityNotFoundException("MatchingCampaign", campaign_id)

            if campaign.status == CampaignStatus.BOOKED or campaign.winning_caregiver_id is not None:
                raise ConcurrencyConflictException(
                    f"Campaign '{campaign_id}' has already been booked by caregiver '{campaign.winning_caregiver_id}'. "
                    "Late acceptance cannot claim the slot."
                )

            if campaign.status not in [CampaignStatus.AWAITING_RESPONSES, CampaignStatus.RETRYING]:
                raise InvalidStateTransitionException(
                    current_state=campaign.status.value,
                    attempted_state=CampaignStatus.BOOKED.value,
                    reason="Campaign is not in an active response state."
                )

            caregiver_request = await self.request_repo.get_by_id(request_id)
            if not caregiver_request:
                raise EntityNotFoundException("CaregiverRequest", request_id)

            now = datetime.now(timezone.utc)
            if caregiver_request.status != RequestStatus.PENDING:
                raise InvalidStateTransitionException(
                    current_state=caregiver_request.status.value,
                    attempted_state=RequestStatus.ACCEPTED.value,
                    reason="Request has already expired, been withdrawn, or previously handled."
                )

            if now > caregiver_request.expires_at:
                caregiver_request.status = RequestStatus.EXPIRED
                await self.request_repo.update(caregiver_request)
                raise InvalidStateTransitionException(
                    current_state=RequestStatus.EXPIRED.value,
                    attempted_state=RequestStatus.ACCEPTED.value,
                    reason="Caregiver request response deadline has passed."
                )

            # 1. Update winning request status
            caregiver_request.status = RequestStatus.ACCEPTED
            caregiver_request.responded_at = now
            await self.request_repo.update(caregiver_request)

            # 2. Create the single official booking
            booking_id = f"book_{uuid.uuid4().hex[:12]}"
            case = await self.case_repo.get_by_id(campaign.case_id)
            service_loc = case.location_address if case else "Patient Address"

            booking = Booking(
                id=booking_id,
                case_id=campaign.case_id,
                campaign_id=campaign.id,
                caregiver_id=caregiver_id,
                caregiver_name=caregiver_request.caregiver_name,
                status=BookingStatus.CONFIRMED,
                scheduled_time=case.scheduling_preference if case else "same_day",
                service_location=service_loc,
                created_at=now,
                notes="Confirmed via sva.ai atomic matching claim",
            )
            saved_booking = await self.booking_repo.create(booking)

            # 3. Update campaign state to BOOKED
            campaign.status = CampaignStatus.BOOKED
            campaign.winning_caregiver_id = caregiver_id
            campaign.booking_id = saved_booking.id
            await self.campaign_repo.update(campaign)

            # 4. Withdraw all other outstanding requests in this campaign
            all_requests = await self.request_repo.get_by_campaign_id(campaign.id)
            for req in all_requests:
                if req.id != request_id and req.status == RequestStatus.PENDING:
                    req.status = RequestStatus.WITHDRAWN
                    await self.request_repo.update(req)
                    # Queue withdrawal notification message (failure does not rollback booking)
                    try:
                        await self.messaging_provider.send_message(
                            recipient=req.caregiver_id,
                            content=(
                                f"Namaste {req.caregiver_name}, the care request for campaign {campaign.id[:8]} "
                                "has been fulfilled by another caregiver. Thank you for your readiness."
                            ),
                            intent=MessageIntent.WITHDRAWAL_NOTICE,
                            campaign_id=campaign.id,
                            simulate_delivery=True,
                        )
                    except Exception as e:
                        # Notification failure must not roll back confirmed booking
                        pass

            # 5. Queue patient confirmation message
            try:
                patient_phone = case.patient_phone if (case and case.patient_phone) else "patient"
                await self.messaging_provider.send_message(
                    recipient=patient_phone,
                    content=(
                        f"Great news! Your caregiver {caregiver_request.caregiver_name} has confirmed your booking "
                        f"(Booking ID: {saved_booking.id}). They will arrive for your scheduled visit."
                    ),
                    intent=MessageIntent.BOOKING_CONFIRMATION_PATIENT,
                    campaign_id=campaign.id,
                    simulate_delivery=True,
                )
            except Exception:
                pass

            return saved_booking

    async def get_booking(self, booking_id: str) -> Booking:
        booking = await self.booking_repo.get_by_id(booking_id)
        if not booking:
            raise EntityNotFoundException("Booking", booking_id)
        return booking

    async def list_bookings(self, limit: int = 50) -> List[Booking]:
        return await self.booking_repo.list_all(limit=limit)

    async def cancel_booking(self, booking_id: str, reason: str = "") -> Booking:
        booking = await self.get_booking(booking_id)
        if booking.status == BookingStatus.CANCELLED:
            return booking

        booking.status = BookingStatus.CANCELLED
        booking.notes = f"{booking.notes or ''} | Cancelled: {reason}".strip()
        return await self.booking_repo.update(booking)
