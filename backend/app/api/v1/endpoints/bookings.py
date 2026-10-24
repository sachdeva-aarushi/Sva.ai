from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List

from app.schemas.booking import BookingResponse, BookingCancelRequest
from app.services.booking_service import BookingService
from app.api.deps import get_booking_service, get_container

router = APIRouter(prefix="/bookings", tags=["Confirmed Bookings"])


@router.get("", response_model=List[BookingResponse])
async def list_bookings(
    limit: int = 50,
    booking_service: BookingService = Depends(get_booking_service),
):
    """
    List all confirmed bookings.
    """
    bookings = await booking_service.list_bookings(limit=limit)
    return [
        BookingResponse(
            id=b.id,
            case_id=b.case_id,
            campaign_id=b.campaign_id,
            caregiver_id=b.caregiver_id,
            caregiver_name=b.caregiver_name,
            status=b.status,
            scheduled_time=b.scheduled_time,
            service_location=b.service_location,
            created_at=b.created_at,
            notes=b.notes,
        )
        for b in bookings
    ]


@router.get("/{booking_id}", response_model=BookingResponse)
async def get_booking(
    booking_id: str,
    booking_service: BookingService = Depends(get_booking_service),
):
    """
    Retrieve booking details by booking ID.
    """
    b = await booking_service.get_booking(booking_id)
    return BookingResponse(
        id=b.id,
        case_id=b.case_id,
        campaign_id=b.campaign_id,
        caregiver_id=b.caregiver_id,
        caregiver_name=b.caregiver_name,
        status=b.status,
        scheduled_time=b.scheduled_time,
        service_location=b.service_location,
        created_at=b.created_at,
        notes=b.notes,
    )


@router.post("/{booking_id}/cancel", response_model=BookingResponse)
async def cancel_booking(
    booking_id: str,
    request: BookingCancelRequest,
    booking_service: BookingService = Depends(get_booking_service),
):
    """
    Cancel a confirmed booking.
    """
    b = await booking_service.cancel_booking(booking_id, reason=request.reason or "")
    return BookingResponse(
        id=b.id,
        case_id=b.case_id,
        campaign_id=b.campaign_id,
        caregiver_id=b.caregiver_id,
        caregiver_name=b.caregiver_name,
        status=b.status,
        scheduled_time=b.scheduled_time,
        service_location=b.service_location,
        created_at=b.created_at,
        notes=b.notes,
    )


class ConnectBookingRequest(BaseModel):
    session_id: str
    consent: bool


@router.post("/connect")
async def connect_booking(
    req: ConnectBookingRequest,
    container=Depends(get_container),
):
    """
    Connects patient to caregiver per AGENTS.md Invariants:
    1. Consent must be explicit (consent=True).
    2. Triage must exist.
    3. Emergency cases are strictly blocked (409 Conflict).
    4. INSTANT mode for atomic slot claim, or REQUEST mode for campaign invites.
    5. Honest NO_MATCH with GP-teleconsult fallback.
    """
    if not req.consent:
        raise HTTPException(
            status_code=400,
            detail="Explicit patient consent is required to connect to a caregiver."
        )

    # 1. Fetch case and triage
    case = await container.case_repo.get_by_id(req.session_id)
    triage = await container.triage_repo.get_by_case_id(req.session_id)

    if not triage and case:
        # Check if triage can be evaluated on the fly
        triage = await container.triage_service.assess_case(req.session_id)

    if not triage:
        raise HTTPException(
            status_code=400,
            detail=f"No triage assessment found for session '{req.session_id}'."
        )

    # 2. EMERGENCY GATE: Refuse emergency cases (409 Conflict)
    is_emergency = (
        triage.is_emergency
        or triage.urgency.value == "immediate"
        or triage.care_category.value == "emergency"
    )
    if is_emergency:
        raise HTTPException(
            status_code=409,
            detail="Emergency case cannot be booked with home caregivers. Immediate 112/108 escalation required."
        )

    # 3. Rank available caregivers
    target_category = triage.care_category
    verified_caregivers = await container.caregiver_repo.list_verified()

    matching_engine = container.matching_service.matching_engine
    ranked = matching_engine.rank_candidates(
        caregivers=verified_caregivers,
        target_category=target_category,
        patient_case=case,
    )
    eligible = [c for c in ranked if c.eligible]

    if not eligible:
        # Honest NO_MATCH with GP-teleconsult fallback
        return {
            "status": "NO_MATCH",
            "session_id": req.session_id,
            "message": "No in-person caregiver currently available in your area.",
            "fallback": {
                "care_category": "gp_teleconsult",
                "recommended_action": "Schedule immediate GP teleconsultation",
            },
        }

    top_candidate = eligible[0]
    cg = top_candidate.caregiver

    # 4. INSTANT MODE vs REQUEST MODE
    # If caregiver has specific confirmed slots -> INSTANT claim
    has_slots = bool(cg.available_slots)
    if has_slots:
        import uuid
        booking_id = f"bk_{uuid.uuid4().hex[:10]}"
        slot = cg.available_slots[0]
        from app.domain.models import Booking
        from app.domain.enums import BookingStatus

        booking = Booking(
            id=booking_id,
            case_id=req.session_id,
            campaign_id=f"instant_{req.session_id}",
            caregiver_id=cg.id,
            caregiver_name=cg.name,
            status=BookingStatus.CONFIRMED,
            scheduled_time=slot,
            service_location=case.location_address or case.city,
            notes=top_candidate.match_explanation,
        )
        saved_booking = await container.booking_repo.create(booking)

        return {
            "status": "CONFIRMED",
            "mode": "INSTANT",
            "booking_id": saved_booking.id,
            "caregiver": {
                "id": cg.id,
                "name": cg.name,
                "rating": cg.rating,
                "slot": slot,
            },
            "reason": top_candidate.match_explanation,
        }

    # REQUEST MODE: Start campaign invites
    campaign = await container.campaign_service.start_campaign(
        case_id=req.session_id,
        target_category=target_category,
    )
    return {
        "status": "REQUESTED",
        "mode": "REQUEST",
        "campaign_id": campaign.id,
        "message": "Outreach campaign dispatched to verified caregivers. First acceptance wins.",
        "top_candidate": {
            "id": cg.id,
            "name": cg.name,
            "reason": top_candidate.match_explanation,
        },
    }
