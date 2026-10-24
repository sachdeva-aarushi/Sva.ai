import asyncio
import pytest
from app.api.deps import Container
from app.domain.enums import CampaignStatus, RequestStatus, BookingStatus
from app.schemas.intake import IntakeCreateRequest
from app.core.exceptions import ConcurrencyConflictException, InvalidStateTransitionException


from app.db.mock_client import MockSupabaseClient


@pytest.fixture(params=["memory", "supabase"])
def clean_container(request):
    if request.param == "supabase":
        mock_db = MockSupabaseClient().as_service_role()
        return Container(backend="supabase", supabase_client=mock_db)
    return Container(backend="memory")


@pytest.mark.asyncio
async def test_single_acceptance_creates_exact_one_booking(clean_container):
    case = await clean_container.intake_service.create_case(
        IntakeCreateRequest(
            city="Delhi",
            location_address="Connaught Place, New Delhi",
            latitude=28.6315,
            longitude=77.2167,
            symptom_text="Papa ko bukhar hai",
        )
    )
    campaign = await clean_container.campaign_service.create_and_start_campaign(case.id, batch_size=3)
    requests = await clean_container.request_repo.get_by_campaign_id(campaign.id)
    assert len(requests) == 3

    # First caregiver accepts
    req1 = requests[0]
    updated_req, booking = await clean_container.response_service.process_response(req1.id, "ACCEPT")

    assert booking is not None
    assert booking.status == BookingStatus.CONFIRMED
    assert booking.caregiver_id == req1.caregiver_id

    # Campaign status must be BOOKED
    updated_camp = await clean_container.campaign_repo.get_by_id(campaign.id)
    assert updated_camp.status == CampaignStatus.BOOKED
    assert updated_camp.winning_caregiver_id == req1.caregiver_id

    # The other requests must be WITHDRAWN
    req2 = await clean_container.request_repo.get_by_id(requests[1].id)
    req3 = await clean_container.request_repo.get_by_id(requests[2].id)
    assert req2.status == RequestStatus.WITHDRAWN
    assert req3.status == RequestStatus.WITHDRAWN

    # Exactly 1 booking in booking repo
    all_bookings = await clean_container.booking_repo.list_all()
    assert len(all_bookings) == 1


@pytest.mark.asyncio
async def test_concurrent_caregiver_acceptances_prevent_duplicate_bookings(clean_container):
    case = await clean_container.intake_service.create_case(
        IntakeCreateRequest(
            city="Delhi",
            location_address="Connaught Place",
            latitude=28.6315,
            longitude=77.2167,
            symptom_text="fever",
        )
    )
    campaign = await clean_container.campaign_service.create_and_start_campaign(case.id, batch_size=5)
    requests = await clean_container.request_repo.get_by_campaign_id(campaign.id)
    assert len(requests) >= 3

    # Fire concurrent acceptance calls simultaneously
    async def try_accept(req):
        try:
            return await clean_container.response_service.process_response(req.id, "ACCEPT")
        except (ConcurrencyConflictException, InvalidStateTransitionException) as exc:
            return ("REJECTED", exc)

    results = await asyncio.gather(*(try_accept(r) for r in requests))

    # Exactly one result must have produced a Booking!
    successful_bookings = [r for r in results if not isinstance(r, tuple) or (len(r) == 2 and r[1] is not None and not isinstance(r[0], str))]
    assert len(successful_bookings) == 1

    # Exactly 1 booking stored in repository
    all_bookings = await clean_container.booking_repo.list_all()
    assert len(all_bookings) == 1


@pytest.mark.asyncio
async def test_late_acceptance_after_booking_is_rejected(clean_container):
    case = await clean_container.intake_service.create_case(
        IntakeCreateRequest(
            city="Delhi",
            location_address="Connaught Place",
            latitude=28.6315,
            longitude=77.2167,
            symptom_text="fever",
        )
    )
    campaign = await clean_container.campaign_service.create_and_start_campaign(case.id, batch_size=2)
    requests = await clean_container.request_repo.get_by_campaign_id(campaign.id)

    # Caregiver 1 accepts
    await clean_container.response_service.process_response(requests[0].id, "ACCEPT")

    # Caregiver 2 attempts late acceptance
    with pytest.raises(InvalidStateTransitionException):
        await clean_container.response_service.process_response(requests[1].id, "ACCEPT")
