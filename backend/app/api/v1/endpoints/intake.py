from fastapi import APIRouter, Depends, status
from app.schemas.intake import (
    IntakeCreateRequest,
    IntakeUpdateRequest,
    SymptomSubmissionRequest,
    IntakeResponse,
)
from app.services.intake_service import IntakeService
from app.api.deps import get_intake_service

router = APIRouter(prefix="/intake", tags=["Patient Intake & Cases"])


@router.post("", response_model=IntakeResponse, status_code=status.HTTP_201_CREATED)
async def create_intake_case(
    request: IntakeCreateRequest,
    intake_service: IntakeService = Depends(get_intake_service),
):
    """
    Step 1: Patient Intake.
    Receives caller/user info from Voice Agent, WhatsApp bot, or Web/Mobile app.
    Normalizes details, creates a structured patient case, extracts symptoms.
    """
    case = await intake_service.create_case(request)
    return IntakeResponse(
        case_id=case.id,
        channel=case.channel,
        patient_name=case.patient_name,
        patient_age=case.patient_age,
        patient_gender=case.patient_gender,
        patient_phone=case.patient_phone,
        city=case.city,
        location_address=case.location_address,
        latitude=case.latitude,
        longitude=case.longitude,
        preferred_language=case.preferred_language,
        symptom_text=case.symptom_text,
        extracted_symptoms=case.extracted_symptoms,
        scheduling_preference=case.scheduling_preference,
        care_category_preference=case.care_category_preference,
        status="PROCESSED",
        created_at=case.created_at,
        updated_at=case.updated_at,
    )


@router.get("/{case_id}", response_model=IntakeResponse)
async def get_intake_case(
    case_id: str,
    intake_service: IntakeService = Depends(get_intake_service),
):
    """
    Retrieve structured patient case details by case ID.
    """
    case = await intake_service.get_case(case_id)
    return IntakeResponse(
        case_id=case.id,
        channel=case.channel,
        patient_name=case.patient_name,
        patient_age=case.patient_age,
        patient_gender=case.patient_gender,
        patient_phone=case.patient_phone,
        city=case.city,
        location_address=case.location_address,
        latitude=case.latitude,
        longitude=case.longitude,
        preferred_language=case.preferred_language,
        symptom_text=case.symptom_text,
        extracted_symptoms=case.extracted_symptoms,
        scheduling_preference=case.scheduling_preference,
        care_category_preference=case.care_category_preference,
        status="PROCESSED",
        created_at=case.created_at,
        updated_at=case.updated_at,
    )


@router.patch("/{case_id}", response_model=IntakeResponse)
async def update_intake_case(
    case_id: str,
    request: IntakeUpdateRequest,
    intake_service: IntakeService = Depends(get_intake_service),
):
    """
    Update intake case information.
    """
    case = await intake_service.update_case(case_id, request)
    return IntakeResponse(
        case_id=case.id,
        channel=case.channel,
        patient_name=case.patient_name,
        patient_age=case.patient_age,
        patient_gender=case.patient_gender,
        patient_phone=case.patient_phone,
        city=case.city,
        location_address=case.location_address,
        latitude=case.latitude,
        longitude=case.longitude,
        preferred_language=case.preferred_language,
        symptom_text=case.symptom_text,
        extracted_symptoms=case.extracted_symptoms,
        scheduling_preference=case.scheduling_preference,
        care_category_preference=case.care_category_preference,
        status="UPDATED",
        created_at=case.created_at,
        updated_at=case.updated_at,
    )


@router.post("/{case_id}/symptoms", response_model=IntakeResponse)
async def submit_symptoms(
    case_id: str,
    request: SymptomSubmissionRequest,
    intake_service: IntakeService = Depends(get_intake_service),
):
    """
    Submit or update symptoms for an existing case.
    """
    case = await intake_service.submit_symptoms(
        case_id,
        symptom_text=request.symptom_text,
        symptoms=request.symptoms,
    )
    return IntakeResponse(
        case_id=case.id,
        channel=case.channel,
        patient_name=case.patient_name,
        patient_age=case.patient_age,
        patient_gender=case.patient_gender,
        patient_phone=case.patient_phone,
        city=case.city,
        location_address=case.location_address,
        latitude=case.latitude,
        longitude=case.longitude,
        preferred_language=case.preferred_language,
        symptom_text=case.symptom_text,
        extracted_symptoms=case.extracted_symptoms,
        scheduling_preference=case.scheduling_preference,
        care_category_preference=case.care_category_preference,
        status="SYMPTOMS_UPDATED",
        created_at=case.created_at,
        updated_at=case.updated_at,
    )
