"""
backend/app/api/v1/endpoints/bookings.py

Booking endpoints:
  GET    /bookings           — list confirmed bookings
  GET    /bookings/{id}      — get a booking by ID
  POST   /bookings/{id}/cancel
  POST   /bookings/connect   — connect patient to caregiver (B5)

POST /bookings/connect safety invariants (AGENTS.md):
  - consent must be explicit (consent=True) → 400 if missing
  - triage must exist → 400 if not found
  - is_emergency=True OR urgency==immediate OR care_category==emergency → 409
  - matching only on verified caregivers (hard gate in engine)
  - INSTANT mode: atomic slot claim; REQUEST mode: campaign engine
  - NO_MATCH: honest response with GP-teleconsult fallback
  - reason strings built from ScoreBreakdown template (no LLM)
"""
from __future__ import annotations

import uuid
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.schemas.booking import BookingResponse, BookingCancelRequest
from app.services.booking_service import BookingService
from app.api.deps import get_booking_service, get_container

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/bookings", tags=["Confirmed Bookings"])

# ──────────────────────────── Schemas ────────────────────────────────────────

class ConnectBookingRequest(BaseModel):
    session_id: str
    consent: bool


# ──────────────────────────── Helpers ────────────────────────────────────────

def _booking_to_response(b) -> BookingResponse:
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


def _is_emergency_triage(triage) -> bool:
    """Return True when triage indicates emergency — checks all 3 signals."""
    if getattr(triage, "is_emergency", False):
        return True
    urgency = getattr(triage, "urgency", None)
    urgency_val = urgency.value if hasattr(urgency, "value") else str(urgency)
    if urgency_val == "immediate":
        return True
    care_cat = getattr(triage, "care_category", None)
    cat_val = care_cat.value if hasattr(care_cat, "value") else str(care_cat)
    return cat_val in ("emergency", "emergency_referral")


# ──────────────────────────── Endpoints ──────────────────────────────────────

@router.get("", response_model=List[BookingResponse])
async def list_bookings(
    limit: int = 50,
    booking_service: BookingService = Depends(get_booking_service),
):
    """List all confirmed bookings."""
    bookings = await booking_service.list_bookings(limit=limit)
    return [_booking_to_response(b) for b in bookings]


@router.get("/{booking_id}", response_model=BookingResponse)
async def get_booking(
    booking_id: str,
    booking_service: BookingService = Depends(get_booking_service),
):
    """Retrieve booking details by booking ID."""
    b = await booking_service.get_booking(booking_id)
    return _booking_to_response(b)


@router.post("/{booking_id}/cancel", response_model=BookingResponse)
async def cancel_booking(
    booking_id: str,
    request: BookingCancelRequest,
    booking_service: BookingService = Depends(get_booking_service),
):
    """Cancel a confirmed booking."""
    b = await booking_service.cancel_booking(booking_id, reason=request.reason or "")
    return _booking_to_response(b)


@router.post("/connect", summary="Connect patient to caregiver")
async def connect_booking(
    req: ConnectBookingRequest,
    container=Depends(get_container),
):
    """
    Connects a patient to a verified caregiver.

    Guards (in order):
      1. Explicit consent required.
      2. Triage assessment must exist for this session.
      3. Emergency/immediate urgency → 409 Conflict.
      4. Verified caregivers ranked by 6-signal engine.
      5. NO_MATCH → honest response with GP-teleconsult fallback.
      6. INSTANT mode (slots available) vs REQUEST mode (campaign).
    """
    # ── 1. Consent guard ─────────────────────────────────────────────────────
    if not req.consent:
        raise HTTPException(
            status_code=400,
            detail="Explicit patient consent (consent=true) is required before connecting to a caregiver.",
        )

    # ── 2. Fetch case + triage ────────────────────────────────────────────────
    case = await container.case_repo.get_by_id(req.session_id)
    triage = await container.triage_repo.get_by_case_id(req.session_id)

    if not triage and case:
        # Attempt on-the-fly triage (non-emergency cases only)
        try:
            triage = await container.triage_service.assess_case(req.session_id)
        except Exception as exc:
            logger.warning("On-the-fly triage failed for session %s: %s", req.session_id, exc)

    if not triage:
        raise HTTPException(
            status_code=400,
            detail=f"No triage assessment found for session '{req.session_id}'. "
                   "Please complete the intake conversation first.",
        )

    # ── 3. Emergency gate (409 Conflict) ─────────────────────────────────────
    if _is_emergency_triage(triage):
        raise HTTPException(
            status_code=409,
            detail=(
                "This case is flagged as an emergency and cannot be booked with a home caregiver. "
                "Please call 112 (national emergency) or 108 (ambulance) immediately."
            ),
        )

    # ── 4. Rank verified caregivers ───────────────────────────────────────────
    target_category = triage.care_category
    urgency_val = triage.urgency.value if hasattr(triage.urgency, "value") else str(triage.urgency)
    require_slot = urgency_val == "same_day"   # same_day → must have confirmed slot

    verified_caregivers = await container.caregiver_repo.list_verified()

    engine = getattr(container.matching_service, "matching_engine", None)
    if engine is None:
        from app.algorithms.matching_engine import CaregiverMatchingEngine
        engine = CaregiverMatchingEngine()
    ranked = engine.rank_candidates(
        caregivers=verified_caregivers,
        target_category=target_category,
        patient_case=case,
        require_slot=require_slot,
    )
    eligible = [c for c in ranked if c.eligible]

    logger.info(
        "connect_booking session=%s category=%s urgency=%s verified=%d eligible=%d",
        req.session_id, target_category, urgency_val, len(verified_caregivers), len(eligible),
    )

    # ── 5. NO_MATCH fallback ──────────────────────────────────────────────────
    if not eligible:
        return {
            "status": "NO_MATCH",
            "session_id": req.session_id,
            "message": (
                "No verified in-person caregiver is currently available in your area "
                f"for {target_category.value}."
            ),
            "fallback": {
                "care_category": "gp_teleconsult",
                "recommended_action": (
                    "We recommend scheduling an immediate GP teleconsultation. "
                    "A doctor can assess remotely and refer you to in-person care."
                ),
                "helpline": "1800-599-0019 (KIRAN, free 24x7)",
            },
        }

    top = eligible[0]
    cg = top.caregiver

    # ── 6. INSTANT mode (caregiver has confirmed slots) ───────────────────────
    if cg.available_slots:
        booking_id = f"bk_{uuid.uuid4().hex[:10]}"
        slot = cg.available_slots[0]

        from app.domain.models import Booking
        from app.domain.enums import BookingStatus

        booking = Booking(
            id=booking_id,
            case_id=req.session_id,
            campaign_id=f"instant_{req.session_id[:8]}",
            caregiver_id=cg.id,
            caregiver_name=cg.name,
            status=BookingStatus.CONFIRMED,
            scheduled_time=slot,
            service_location=getattr(case, "location_address", None) or getattr(case, "city", ""),
            notes=top.match_explanation,
        )
        saved = await container.booking_repo.create(booking)
        logger.info("INSTANT booking created %s → caregiver %s", saved.id, cg.id)

        return {
            "status": "CONFIRMED",
            "mode": "INSTANT",
            "booking_id": saved.id,
            "session_id": req.session_id,
            "caregiver": {
                "id": cg.id,
                "name": cg.name,
                "rating": cg.rating,
                "slot": slot,
                "distance_km": round(top.distance_km, 1) if top.distance_km >= 0 else None,
            },
            "reason": top.match_explanation,
            "score_breakdown": {
                "skill": top.score_breakdown.skill_match,
                "distance": top.score_breakdown.distance_score,
                "availability": top.score_breakdown.availability_score,
                "language": top.score_breakdown.language_match,
                "rating": top.score_breakdown.rating_score,
                "response_rate": top.score_breakdown.response_rate,
                "overall": top.overall_score,
            },
        }

    # ── 7. REQUEST mode (campaign invites) ────────────────────────────────────
    campaign = await container.campaign_service.start_campaign(
        case_id=req.session_id,
        target_category=target_category,
    )
    logger.info("REQUEST campaign created %s for session %s", campaign.id, req.session_id)

    return {
        "status": "REQUESTED",
        "mode": "REQUEST",
        "campaign_id": campaign.id,
        "session_id": req.session_id,
        "message": (
            "Outreach campaign dispatched to verified caregivers. "
            "First acceptance wins; others are automatically withdrawn."
        ),
        "top_candidate": {
            "id": cg.id,
            "name": cg.name,
            "rating": cg.rating,
            "reason": top.match_explanation,
            "distance_km": round(top.distance_km, 1) if top.distance_km >= 0 else None,
        },
    }
