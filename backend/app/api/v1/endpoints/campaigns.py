from fastapi import APIRouter, Depends, status
from typing import List

from app.schemas.campaign import (
    CampaignCreateRequest,
    CampaignResponse,
    CampaignActionResponse,
    CaregiverRequestResponse,
)
from app.schemas.matching import MatchCandidateResponse
from app.services.campaign_service import CampaignService
from app.domain.models import MatchingCampaign
from app.api.deps import get_campaign_service, get_request_repo

router = APIRouter(prefix="/campaigns", tags=["Matching Campaigns & Orchestration"])


def _serialize_campaign(campaign: MatchingCampaign, requests: list) -> CampaignResponse:
    serialized_candidates = [
        MatchCandidateResponse(
            caregiver_id=c.caregiver.id,
            caregiver_name=c.caregiver.name,
            care_category=c.caregiver.care_category.value,
            skills=c.caregiver.skills,
            qualifications=c.caregiver.qualifications,
            verification_status=c.caregiver.verification_status.value,
            languages=c.caregiver.languages,
            address=c.caregiver.address,
            distance_km=c.distance_km,
            rating=c.caregiver.rating,
            available_slots=c.caregiver.available_slots,
            provenance=c.caregiver.provenance,
            eligible=c.eligible,
            exclusion_reasons=c.exclusion_reasons,
            overall_score=c.overall_score,
            score_breakdown=c.score_breakdown,
            match_explanation=c.match_explanation,
        )
        for c in campaign.ranked_candidates
    ]

    serialized_requests = [
        CaregiverRequestResponse(
            id=r.id,
            campaign_id=r.campaign_id,
            caregiver_id=r.caregiver_id,
            caregiver_name=r.caregiver_name,
            caregiver_phone=r.caregiver_phone,
            status=r.status,
            batch_index=r.batch_index,
            created_at=r.created_at,
            expires_at=r.expires_at,
            responded_at=r.responded_at,
            response_notes=r.response_notes,
        )
        for r in requests
    ]

    return CampaignResponse(
        id=campaign.id,
        case_id=campaign.case_id,
        status=campaign.status,
        failure_outcome=campaign.failure_outcome,
        batch_size=campaign.batch_size,
        current_batch_index=campaign.current_batch_index,
        ranked_candidates=serialized_candidates,
        contacted_caregiver_ids=campaign.contacted_caregiver_ids,
        active_requests=serialized_requests,
        winning_caregiver_id=campaign.winning_caregiver_id,
        booking_id=campaign.booking_id,
        created_at=campaign.created_at,
        updated_at=campaign.updated_at,
    )


@router.post("", response_model=CampaignResponse, status_code=status.HTTP_201_CREATED)
async def start_matching_campaign(
    request: CampaignCreateRequest,
    campaign_service: CampaignService = Depends(get_campaign_service),
    request_repo=Depends(get_request_repo),
):
    """
    Step 5: Start a Matching Campaign.
    Ranks candidates, dispatches the initial batch (default 5 caregivers),
    creates requests, and queues availability inquiries.
    """
    campaign = await campaign_service.create_and_start_campaign(
        case_id=request.case_id,
        batch_size=request.batch_size,
    )
    requests = await request_repo.get_by_campaign_id(campaign.id)
    return _serialize_campaign(campaign, requests)


@router.get("/{campaign_id}", response_model=CampaignResponse)
async def get_campaign_status(
    campaign_id: str,
    campaign_service: CampaignService = Depends(get_campaign_service),
    request_repo=Depends(get_request_repo),
):
    """
    Retrieve matching campaign status, ranked candidates, and active request statuses.
    """
    from app.core.exceptions import EntityNotFoundException
    campaign = await campaign_service.campaign_repo.get_by_id(campaign_id)
    if not campaign:
        raise EntityNotFoundException("MatchingCampaign", campaign_id)

    requests = await request_repo.get_by_campaign_id(campaign.id)
    return _serialize_campaign(campaign, requests)


@router.post("/{campaign_id}/pause", response_model=CampaignActionResponse)
async def pause_campaign(
    campaign_id: str,
    campaign_service: CampaignService = Depends(get_campaign_service),
    request_repo=Depends(get_request_repo),
):
    campaign = await campaign_service.pause_campaign(campaign_id)
    requests = await request_repo.get_by_campaign_id(campaign.id)
    return CampaignActionResponse(
        message="Matching campaign paused successfully.",
        campaign=_serialize_campaign(campaign, requests),
    )


@router.post("/{campaign_id}/resume", response_model=CampaignActionResponse)
async def resume_campaign(
    campaign_id: str,
    campaign_service: CampaignService = Depends(get_campaign_service),
    request_repo=Depends(get_request_repo),
):
    campaign = await campaign_service.resume_campaign(campaign_id)
    requests = await request_repo.get_by_campaign_id(campaign.id)
    return CampaignActionResponse(
        message="Matching campaign resumed successfully.",
        campaign=_serialize_campaign(campaign, requests),
    )


@router.post("/{campaign_id}/cancel", response_model=CampaignActionResponse)
async def cancel_campaign(
    campaign_id: str,
    campaign_service: CampaignService = Depends(get_campaign_service),
    request_repo=Depends(get_request_repo),
):
    campaign = await campaign_service.cancel_campaign(campaign_id)
    requests = await request_repo.get_by_campaign_id(campaign.id)
    return CampaignActionResponse(
        message="Matching campaign cancelled and pending requests withdrawn.",
        campaign=_serialize_campaign(campaign, requests),
    )


@router.post("/{campaign_id}/progress", response_model=CampaignResponse)
async def progress_campaign(
    campaign_id: str,
    campaign_service: CampaignService = Depends(get_campaign_service),
    request_repo=Depends(get_request_repo),
):
    """
    Evaluates pending requests. If requests expired/declined, triggers progression to next batch.
    """
    campaign = await campaign_service.progress_campaign(campaign_id)
    requests = await request_repo.get_by_campaign_id(campaign.id)
    return _serialize_campaign(campaign, requests)
