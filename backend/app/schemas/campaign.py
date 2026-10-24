from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field

from app.domain.enums import CampaignStatus, RequestStatus, CampaignFailureOutcome
from app.schemas.matching import MatchCandidateResponse


class CampaignCreateRequest(BaseModel):
    case_id: str
    batch_size: Optional[int] = Field(None, ge=1, le=20)


class CaregiverRequestResponse(BaseModel):
    id: str
    campaign_id: str
    caregiver_id: str
    caregiver_name: str
    caregiver_phone: Optional[str] = None
    status: RequestStatus
    batch_index: int
    created_at: datetime
    expires_at: datetime
    responded_at: Optional[datetime] = None
    response_notes: Optional[str] = None


class CampaignResponse(BaseModel):
    id: str
    case_id: str
    status: CampaignStatus
    failure_outcome: CampaignFailureOutcome
    batch_size: int
    current_batch_index: int
    ranked_candidates: List[MatchCandidateResponse]
    contacted_caregiver_ids: List[str]
    active_requests: List[CaregiverRequestResponse]
    winning_caregiver_id: Optional[str] = None
    booking_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class CaregiverResponseSubmission(BaseModel):
    action: str = Field(..., description="'ACCEPT' or 'DECLINE'")
    notes: Optional[str] = None


class CampaignActionResponse(BaseModel):
    message: str
    campaign: CampaignResponse
