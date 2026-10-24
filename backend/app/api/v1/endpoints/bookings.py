from fastapi import APIRouter, Depends
from typing import List

from app.schemas.booking import BookingResponse, BookingCancelRequest
from app.services.booking_service import BookingService
from app.api.deps import get_booking_service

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
