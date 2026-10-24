import pytest
from app.api.deps import Container
from app.domain.enums import (
    CampaignStatus,
    RequestStatus,
)
from app.schemas.intake import IntakeCreateRequest


from app.db.mock_client import MockSupabaseClient


@pytest.fixture(params=["memory", "supabase"])
def clean_container(request):
    if request.param == "supabase":
        mock_db = MockSupabaseClient().as_service_role()
        return Container(backend="supabase", supabase_client=mock_db)
    return Container(backend="memory")


@pytest.mark.asyncio
async def test_campaign_start_and_batch_dispatch(clean_container):
    # 1. Create intake case
    case = await clean_container.intake_service.create_case(
        IntakeCreateRequest(
            city="Delhi",
            location_address="Connaught Place, New Delhi",
            latitude=28.6315,
            longitude=77.2167,
            symptom_text="Papa ko do din se tez bukhar hai",
        )
    )

    # 2. Start campaign
    campaign = await clean_container.campaign_service.create_and_start_campaign(
        case_id=case.id,
        batch_size=5,
    )

    assert campaign.status == CampaignStatus.AWAITING_RESPONSES
    assert len(campaign.ranked_candidates) > 0
    # Batch size is 5, but let's check how many eligible uncontacted caregivers exist
    requests = await clean_container.request_repo.get_by_campaign_id(campaign.id)
    assert len(requests) <= 5
    assert len(requests) > 0
    assert all(r.status == RequestStatus.PENDING for r in requests)
    assert campaign.current_batch_index == 0


@pytest.mark.asyncio
async def test_campaign_pause_and_resume(clean_container):
    case = await clean_container.intake_service.create_case(
        IntakeCreateRequest(
            city="Delhi",
            location_address="Connaught Place",
            latitude=28.6315,
            longitude=77.2167,
            symptom_text="fever",
        )
    )
    campaign = await clean_container.campaign_service.create_and_start_campaign(case.id)

    # Pause
    paused = await clean_container.campaign_service.pause_campaign(campaign.id)
    assert paused.status == CampaignStatus.PAUSED

    # Resume
    resumed = await clean_container.campaign_service.resume_campaign(campaign.id)
    assert resumed.status == CampaignStatus.AWAITING_RESPONSES


@pytest.mark.asyncio
async def test_campaign_cancel_withdraws_pending_requests(clean_container):
    case = await clean_container.intake_service.create_case(
        IntakeCreateRequest(
            city="Delhi",
            location_address="Connaught Place",
            latitude=28.6315,
            longitude=77.2167,
            symptom_text="fever",
        )
    )
    campaign = await clean_container.campaign_service.create_and_start_campaign(case.id)

    cancelled = await clean_container.campaign_service.cancel_campaign(campaign.id)
    assert cancelled.status == CampaignStatus.CANCELLED

    requests = await clean_container.request_repo.get_by_campaign_id(campaign.id)
    assert all(r.status == RequestStatus.WITHDRAWN for r in requests)


@pytest.mark.asyncio
async def test_campaign_decline_retry_and_exhaustion(clean_container):
    # Set small batch size of 2 to test progression through batches
    case = await clean_container.intake_service.create_case(
        IntakeCreateRequest(
            city="Delhi",
            location_address="Connaught Place",
            latitude=28.6315,
            longitude=77.2167,
            symptom_text="fever and cough",
        )
    )
    campaign = await clean_container.campaign_service.create_and_start_campaign(
        case.id,
        batch_size=2,
    )
    assert campaign.status == CampaignStatus.AWAITING_RESPONSES

    # First batch requests
    reqs_batch0 = await clean_container.request_repo.get_by_campaign_id(campaign.id)
    assert len(reqs_batch0) == 2

    # Caregivers in batch 0 decline
    for r in reqs_batch0:
        await clean_container.response_service.process_response(r.id, "DECLINE")

    # Campaign should have progressed to next batch (RETRYING -> AWAITING_RESPONSES)
    updated_campaign = await clean_container.campaign_repo.get_by_id(campaign.id)
    assert updated_campaign.current_batch_index == 1

    all_reqs = await clean_container.request_repo.get_by_campaign_id(campaign.id)
    assert len(all_reqs) > 2  # new requests added
