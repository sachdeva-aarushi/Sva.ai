from fastapi import APIRouter, Depends
from app.schemas.triage import TriageAssessmentRequest, TriageAssessmentResponse
from app.services.triage_service import TriageService
from app.api.deps import get_triage_service

router = APIRouter(prefix="/triage", tags=["Clinical Triage & Emergency Routing"])


@router.post("/assess", response_model=TriageAssessmentResponse)
async def assess_case_triage(
    request: TriageAssessmentRequest,
    triage_service: TriageService = Depends(get_triage_service),
):
    """
    Step 2: Symptom Processing and Triage.
    Evaluates patient symptoms, identifies care category, urgency, red flags,
    and returns immediate emergency escalation if critical danger signs are detected.
    """
    assessment = await triage_service.assess_case(request.case_id)
    return TriageAssessmentResponse(
        case_id=assessment.case_id,
        care_category=assessment.care_category,
        urgency=assessment.urgency,
        is_emergency=assessment.is_emergency,
        red_flags=assessment.red_flags,
        reasoning=assessment.reasoning,
        recommended_action=assessment.recommended_action,
        safety_escalation=assessment.safety_escalation,
        follow_up_questions=assessment.follow_up_questions,
        created_at=assessment.created_at,
    )


@router.get("/{case_id}", response_model=TriageAssessmentResponse)
async def get_case_triage(
    case_id: str,
    triage_service: TriageService = Depends(get_triage_service),
):
    """
    Retrieve clinical triage evaluation for a patient case.
    """
    assessment = await triage_service.get_assessment(case_id)
    return TriageAssessmentResponse(
        case_id=assessment.case_id,
        care_category=assessment.care_category,
        urgency=assessment.urgency,
        is_emergency=assessment.is_emergency,
        red_flags=assessment.red_flags,
        reasoning=assessment.reasoning,
        recommended_action=assessment.recommended_action,
        safety_escalation=assessment.safety_escalation,
        follow_up_questions=assessment.follow_up_questions,
        created_at=assessment.created_at,
    )
