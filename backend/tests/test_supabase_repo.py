import pytest
from datetime import datetime, timezone, timedelta

from app.db.mock_client import MockSupabaseClient
from app.domain.enums import CareCategory, IntakeChannel, RequestStatus, CampaignStatus, BookingStatus
from app.domain.models import (
    PatientCase,
    SymptomItem,
    TriageAssessment,
    CaregiverProfile,
    MatchingCampaign,
    CaregiverRequest,
    Booking,
    OutboxMessage,
)
from app.domain.enums import MessageIntent, MessageDeliveryState
from app.repositories.supabase_repo import (
    SupabasePatientCaseRepository,
    SupabaseTriageAssessmentRepository,
    SupabaseCaregiverRepository,
    SupabaseMatchingCampaignRepository,
    SupabaseCaregiverRequestRepository,
    SupabaseBookingRepository,
    SupabaseOutboxRepository,
)


@pytest.fixture
def mock_db():
    return MockSupabaseClient().as_service_role()


@pytest.mark.asyncio
async def test_supabase_patient_case_repo(mock_db):
    repo = SupabasePatientCaseRepository(client=mock_db)
    case = PatientCase(
        id="case-sb-1",
        channel=IntakeChannel.VOICE_CALL,
        patient_name="Daadi Devi",
        city="Delhi",
        preferred_language="Hindi",
        symptom_text="Fever for two days",
        extracted_symptoms=[SymptomItem(symptom="fever", severity="moderate")],
    )

    created = await repo.create(case)
    assert created.id == "case-sb-1"

    fetched = await repo.get_by_id("case-sb-1")
    assert fetched is not None
    assert fetched.patient_name == "Daadi Devi"

    case.patient_name = "Daadi Devi Updated"
    updated = await repo.update(case)
    assert updated.patient_name == "Daadi Devi Updated"

    all_cases = await repo.list_all()
    assert len(all_cases) == 1


@pytest.mark.asyncio
async def test_supabase_triage_assessment_repo(mock_db):
    repo = SupabaseTriageAssessmentRepository(client=mock_db)
    assessment = TriageAssessment(
        case_id="case-sb-1",
        care_category=CareCategory.NURSE,
        urgency="same_day", # type: ignore
        is_emergency=False,
        red_flags=[],
        reasoning="Moderate symptoms indicate home nursing care",
    )

    saved = await repo.save(assessment)
    assert saved.case_id == "case-sb-1"

    fetched = await repo.get_by_case_id("case-sb-1")
    assert fetched is not None
    assert fetched.care_category == CareCategory.NURSE


@pytest.mark.asyncio
async def test_supabase_caregiver_repo(mock_db):
    repo = SupabaseCaregiverRepository(client=mock_db)
    caregiver = CaregiverProfile(
        id="cg-sb-1",
        name="Priya Sharma",
        care_category=CareCategory.NURSE,
        skills=["iv_infusion", "wound_care"],
        latitude=28.6315,
        longitude=77.2167,
        address="Connaught Place, Delhi",
        rating=4.9,
    )

    saved = await repo.save(caregiver)
    assert saved.id == "cg-sb-1"

    fetched = await repo.get_by_id("cg-sb-1")
    assert fetched is not None
    assert fetched.name == "Priya Sharma"

    nurses = await repo.list_by_care_category(CareCategory.NURSE)
    assert len(nurses) == 1

    all_cg = await repo.list_all()
    assert len(all_cg) == 1


@pytest.mark.asyncio
async def test_supabase_campaign_and_request_and_booking_repo(mock_db):
    camp_repo = SupabaseMatchingCampaignRepository(client=mock_db)
    req_repo = SupabaseCaregiverRequestRepository(client=mock_db)
    book_repo = SupabaseBookingRepository(client=mock_db)
    outbox_repo = SupabaseOutboxRepository(client=mock_db)

    # 1. Campaign
    campaign = MatchingCampaign(
        id="camp-sb-1",
        case_id="case-sb-1",
        status=CampaignStatus.AWAITING_RESPONSES,
    )
    await camp_repo.create(campaign)
    fetched_camp = await camp_repo.get_by_id("camp-sb-1")
    assert fetched_camp is not None
    assert fetched_camp.status == CampaignStatus.AWAITING_RESPONSES

    # 2. Requests
    req = CaregiverRequest(
        id="req-sb-1",
        campaign_id="camp-sb-1",
        caregiver_id="cg-sb-1",
        caregiver_name="Priya Sharma",
        status=RequestStatus.PENDING,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=15),
    )
    await req_repo.create(req)
    reqs = await req_repo.get_by_campaign_id("camp-sb-1")
    assert len(reqs) == 1
    assert reqs[0].status == RequestStatus.PENDING

    req.status = RequestStatus.ACCEPTED
    await req_repo.update(req)
    accepted_reqs = await req_repo.list_by_status(RequestStatus.ACCEPTED)
    assert len(accepted_reqs) == 1

    # 3. Booking
    booking = Booking(
        id="book-sb-1",
        case_id="case-sb-1",
        campaign_id="camp-sb-1",
        caregiver_id="cg-sb-1",
        caregiver_name="Priya Sharma",
        status=BookingStatus.CONFIRMED,
        service_location="Connaught Place, Delhi",
    )
    await book_repo.create(booking)
    fetched_book = await book_repo.get_by_id("book-sb-1")
    assert fetched_book is not None
    assert fetched_book.caregiver_name == "Priya Sharma"

    # 4. Outbox
    outbox = OutboxMessage(
        id="out-sb-1",
        campaign_id="camp-sb-1",
        recipient="+919810011001",
        intent=MessageIntent.AVAILABILITY_INQUIRY,
        content="New care request on SVA.ai",
        state=MessageDeliveryState.QUEUED,
    )
    await outbox_repo.create(outbox)
    fetched_out = await outbox_repo.get_by_id("out-sb-1")
    assert fetched_out is not None
    assert fetched_out.content == "New care request on SVA.ai"
