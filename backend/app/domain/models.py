from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field

from app.domain.enums import (
    CareCategory,
    UrgencyLevel,
    IntakeChannel,
    CampaignStatus,
    RequestStatus,
    CampaignFailureOutcome,
    MessageDeliveryState,
    MessageIntent,
    BookingStatus,
    VerificationStatus,
)


class SymptomItem(BaseModel):
    symptom: str
    duration: Optional[str] = None
    severity: Optional[str] = "mild"  # mild, moderate, severe
    flags: List[str] = Field(default_factory=list)


class PatientCase(BaseModel):
    id: str
    channel: IntakeChannel = IntakeChannel.VOICE_CALL
    patient_name: Optional[str] = "Confidential Patient"
    patient_age: Optional[int] = None
    patient_gender: Optional[str] = None
    patient_phone: Optional[str] = None
    city: str = "Delhi"
    location_address: str = ""
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    preferred_language: str = "Hindi"
    symptom_text: str = ""
    extracted_symptoms: List[SymptomItem] = Field(default_factory=list)
    scheduling_preference: Optional[str] = "same_day"
    care_category_preference: Optional[CareCategory] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class EmergencySafetyPlan(BaseModel):
    call_number: str = "108"
    nearest_hospital_guidance: str = "Proceed immediately to the nearest tertiary/emergency hospital."
    emergency_contact_advised: bool = True
    critical_warning: str = (
        "CRITICAL: Immediate medical intervention required. Do not delay or wait for a home caregiver."
    )


class TriageAssessment(BaseModel):
    case_id: str
    care_category: CareCategory
    urgency: UrgencyLevel
    is_emergency: bool = False
    red_flags: List[str] = Field(default_factory=list)
    reasoning: str = ""
    recommended_action: str = ""
    safety_escalation: Optional[EmergencySafetyPlan] = None
    follow_up_questions: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CaregiverProfile(BaseModel):
    id: str
    name: str
    care_category: CareCategory
    skills: List[str] = Field(default_factory=list)
    qualifications: List[str] = Field(default_factory=list)
    verification_status: VerificationStatus = VerificationStatus.VERIFIED
    languages: List[str] = Field(default_factory=list)
    latitude: float
    longitude: float
    address: str
    rating: float = 4.5  # 0.0 - 5.0
    total_visits: int = 10
    available_slots: List[str] = Field(default_factory=list)  # e.g., ["today_2pm", "today_4pm", "same_day"]
    response_rate: float = 0.95  # Historical campaign accept-rate [0.0, 1.0]
    source_url: Optional[str] = None
    discovery_timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    provenance: str = "internal_directory"


class ScoreBreakdown(BaseModel):
    skill_match: float = 0.0
    distance_score: float = 0.0
    availability_score: float = 0.0
    language_match: float = 0.0
    rating_score: float = 0.0
    review_tags_score: float = 0.5   # 0.5 = neutral (no tags); >0.5 = positive
    response_rate: float = 0.95      # historical accept-rate [0.0, 1.0]


class MatchCandidate(BaseModel):
    caregiver: CaregiverProfile
    eligible: bool = True
    exclusion_reasons: List[str] = Field(default_factory=list)
    overall_score: float = 0.0
    score_breakdown: ScoreBreakdown = Field(default_factory=ScoreBreakdown)
    match_explanation: str = ""
    distance_km: float = 0.0


class CaregiverRequest(BaseModel):
    id: str
    campaign_id: str
    caregiver_id: str
    caregiver_name: str
    caregiver_phone: Optional[str] = None
    status: RequestStatus = RequestStatus.PENDING
    batch_index: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime
    responded_at: Optional[datetime] = None
    response_notes: Optional[str] = None


class MatchingCampaign(BaseModel):
    id: str
    case_id: str
    status: CampaignStatus = CampaignStatus.CREATED
    failure_outcome: CampaignFailureOutcome = CampaignFailureOutcome.NONE
    batch_size: int = 5
    current_batch_index: int = 0
    ranked_candidates: List[MatchCandidate] = Field(default_factory=list)
    contacted_caregiver_ids: List[str] = Field(default_factory=list)
    winning_caregiver_id: Optional[str] = None
    booking_id: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Booking(BaseModel):
    id: str
    case_id: str
    campaign_id: str
    caregiver_id: str
    caregiver_name: str
    status: BookingStatus = BookingStatus.CONFIRMED
    scheduled_time: str = "same_day"
    service_location: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    notes: Optional[str] = "Booked via sva.ai matching engine"


class OutboxMessage(BaseModel):
    id: str
    campaign_id: Optional[str] = None
    recipient: str
    intent: MessageIntent
    channel: str = "mock_whatsapp"
    content: str
    state: MessageDeliveryState = MessageDeliveryState.QUEUED
    attempts: int = 0
    last_error: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
