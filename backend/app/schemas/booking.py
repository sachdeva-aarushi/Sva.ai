from typing import Optional
from datetime import datetime
from pydantic import BaseModel

from app.domain.enums import BookingStatus


class BookingResponse(BaseModel):
    id: str
    case_id: str
    campaign_id: str
    caregiver_id: str
    caregiver_name: str
    status: BookingStatus
    scheduled_time: str
    service_location: str
    created_at: datetime
    notes: Optional[str] = None


class BookingCancelRequest(BaseModel):
    reason: Optional[str] = "Patient requested cancellation"
