from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional

from app.schemas.campaign import (
    CaregiverRequestResponse,
    CaregiverResponseSubmission,
)
from app.schemas.booking import BookingResponse
from app.services.response_service import CaregiverResponseService
from app.api.deps import get_response_service, get_request_repo
from app.core.config import settings

router = APIRouter(prefix="/requests", tags=["Caregiver Availability Requests"])


@router.get("", response_model=List[CaregiverRequestResponse])
async def list_caregiver_requests(
    campaign_id: Optional[str] = None,
    request_repo=Depends(get_request_repo),
):
    """
    List all caregiver availability requests, optionally filtered by campaign ID.
    """
    if campaign_id:
        requests = await request_repo.get_by_campaign_id(campaign_id)
    else:
        # All requests across campaigns
        requests = list(request_repo._requests.values())

    return [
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


@router.get("/{request_id}", response_model=CaregiverRequestResponse)
async def get_caregiver_request(
    request_id: str,
    request_repo=Depends(get_request_repo),
):
    from app.core.exceptions import EntityNotFoundException
    req = await request_repo.get_by_id(request_id)
    if not req:
        raise EntityNotFoundException("CaregiverRequest", request_id)

    return CaregiverRequestResponse(
        id=req.id,
        campaign_id=req.campaign_id,
        caregiver_id=req.caregiver_id,
        caregiver_name=req.caregiver_name,
        caregiver_phone=req.caregiver_phone,
        status=req.status,
        batch_index=req.batch_index,
        created_at=req.created_at,
        expires_at=req.expires_at,
        responded_at=req.responded_at,
        response_notes=req.response_notes,
    )


@router.post("/{request_id}/respond")
async def respond_to_request(
    request_id: str,
    submission: CaregiverResponseSubmission,
    response_service: CaregiverResponseService = Depends(get_response_service),
):
    """
    Step 7 & 8: Process caregiver response through provider-neutral interface.
    Validates state transitions:
    - If ACCEPT: atomically claims winning caregiver and creates confirmed booking.
    - If DECLINE: records decline and checks campaign retry progression.
    """
    updated_req, booking = await response_service.process_response(
        request_id=request_id,
        action=submission.action,
        notes=submission.notes,
    )

    resp_data = {
        "message": f"Response '{submission.action}' processed successfully.",
        "request": CaregiverRequestResponse(
            id=updated_req.id,
            campaign_id=updated_req.campaign_id,
            caregiver_id=updated_req.caregiver_id,
            caregiver_name=updated_req.caregiver_name,
            caregiver_phone=updated_req.caregiver_phone,
            status=updated_req.status,
            batch_index=updated_req.batch_index,
            created_at=updated_req.created_at,
            expires_at=updated_req.expires_at,
            responded_at=updated_req.responded_at,
            response_notes=updated_req.response_notes,
        ),
        "booking": None,
    }

    if booking:
        resp_data["booking"] = BookingResponse(
            id=booking.id,
            case_id=booking.case_id,
            campaign_id=booking.campaign_id,
            caregiver_id=booking.caregiver_id,
            caregiver_name=booking.caregiver_name,
            status=booking.status,
            scheduled_time=booking.scheduled_time,
            service_location=booking.service_location,
            created_at=booking.created_at,
            notes=booking.notes,
        )

    return resp_data


@router.post("/{request_id}/simulate-response")
async def simulate_response(
    request_id: str,
    submission: CaregiverResponseSubmission,
    response_service: CaregiverResponseService = Depends(get_response_service),
):
    """
    Development-only endpoint for simulating caregiver WhatsApp response.
    Disabled in production.
    """
    if not settings.ALLOW_DEV_RESPONSE_SIMULATION or settings.ENVIRONMENT == "production":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Simulation endpoints are disabled in non-development environments.",
        )

    return await respond_to_request(
        request_id=request_id,
        submission=submission,
        response_service=response_service,
    )
