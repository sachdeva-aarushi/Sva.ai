from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field

from app.domain.enums import IntakeChannel, CareCategory
from app.domain.models import SymptomItem


class IntakeCreateRequest(BaseModel):
    channel: IntakeChannel = IntakeChannel.VOICE_CALL
    patient_name: Optional[str] = "Confidential Patient"
    patient_age: Optional[int] = Field(None, ge=0, le=130)
    patient_gender: Optional[str] = None
    patient_phone: Optional[str] = None
    city: str = "Delhi"
    location_address: str = "Connaught Place, New Delhi"
    latitude: Optional[float] = 28.6315
    longitude: Optional[float] = 77.2167
    preferred_language: str = "Hindi"
    symptom_text: str = Field(..., min_length=2, description="Patient's reported symptoms in plain language / Hinglish / regional language")
    scheduling_preference: Optional[str] = "same_day"
    care_category_preference: Optional[CareCategory] = None


class IntakeUpdateRequest(BaseModel):
    patient_name: Optional[str] = None
    patient_age: Optional[int] = None
    patient_gender: Optional[str] = None
    patient_phone: Optional[str] = None
    city: Optional[str] = None
    location_address: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    preferred_language: Optional[str] = None
    symptom_text: Optional[str] = None
    scheduling_preference: Optional[str] = None
    care_category_preference: Optional[CareCategory] = None


class SymptomSubmissionRequest(BaseModel):
    symptom_text: Optional[str] = None
    symptoms: Optional[List[SymptomItem]] = None


class IntakeResponse(BaseModel):
    case_id: str
    channel: IntakeChannel
    patient_name: Optional[str]
    patient_age: Optional[int]
    patient_gender: Optional[str]
    patient_phone: Optional[str] = None
    city: str
    location_address: str
    latitude: Optional[float]
    longitude: Optional[float]
    preferred_language: str
    symptom_text: str
    extracted_symptoms: List[SymptomItem]
    scheduling_preference: Optional[str]
    care_category_preference: Optional[CareCategory]
    status: str
    created_at: datetime
    updated_at: datetime
