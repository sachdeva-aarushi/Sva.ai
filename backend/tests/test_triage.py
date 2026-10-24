import pytest
from app.services.triage_service import TriageService
from app.repositories.in_memory import InMemoryTriageAssessmentRepository, InMemoryPatientCaseRepository
from app.domain.models import PatientCase, SymptomItem
from app.domain.enums import CareCategory, UrgencyLevel, IntakeChannel


@pytest.fixture
def triage_service():
    case_repo = InMemoryPatientCaseRepository()
    triage_repo = InMemoryTriageAssessmentRepository()
    return TriageService(triage_repo=triage_repo, case_repo=case_repo)


@pytest.mark.asyncio
async def test_emergency_chest_pain_and_sweating(triage_service):
    case = PatientCase(
        id="case_cardiac",
        channel=IntakeChannel.VOICE_CALL,
        symptom_text="Papa ko chest mein severe pain ho raha hai aur bahut paseena aa raha hai",
        extracted_symptoms=[
            SymptomItem(symptom="chest_pain", severity="severe", flags=["RED_FLAG"]),
            SymptomItem(symptom="diaphoresis_sweating", severity="severe", flags=["RED_FLAG"]),
        ],
    )
    await triage_service.case_repo.create(case)

    assessment = await triage_service.assess_case("case_cardiac")

    assert assessment.is_emergency is True
    assert assessment.care_category == CareCategory.EMERGENCY
    assert assessment.urgency == UrgencyLevel.IMMEDIATE
    assert assessment.safety_escalation is not None
    assert assessment.safety_escalation.call_number == "108"
    assert "Call 108" in assessment.recommended_action or "108" in assessment.recommended_action
    assert len(assessment.red_flags) > 0


@pytest.mark.asyncio
async def test_emergency_unresponsive_patient(triage_service):
    case = PatientCase(
        id="case_unresponsive",
        channel=IntakeChannel.WHATSAPP,
        symptom_text="Patient behosh ho gaye hain aur response nahi de rahe",
        extracted_symptoms=[
            SymptomItem(symptom="unresponsive", severity="severe", flags=["RED_FLAG"]),
        ],
    )
    await triage_service.case_repo.create(case)

    assessment = await triage_service.assess_case("case_unresponsive")

    assert assessment.is_emergency is True
    assert assessment.care_category == CareCategory.EMERGENCY
    assert assessment.urgency == UrgencyLevel.IMMEDIATE


@pytest.mark.asyncio
async def test_paramedic_trauma_routing(triage_service):
    case = PatientCase(
        id="case_fall_fracture",
        channel=IntakeChannel.VOICE_CALL,
        symptom_text="Dadaji bathroom mein gir gaye, pair ki haddi toot gayi hai shayad",
        extracted_symptoms=[
            SymptomItem(symptom="fracture_trauma", severity="moderate", flags=[]),
        ],
    )
    await triage_service.case_repo.create(case)

    assessment = await triage_service.assess_case("case_fall_fracture")

    assert assessment.is_emergency is False
    assert assessment.care_category == CareCategory.PARAMEDIC
    assert assessment.urgency == UrgencyLevel.IMMEDIATE


@pytest.mark.asyncio
async def test_nurse_routing_for_fever_and_minimal_followup(triage_service):
    case = PatientCase(
        id="case_fever",
        channel=IntakeChannel.VOICE_CALL,
        symptom_text="Papa ko do din se bukhar hai aur khansi bhi hai",
        extracted_symptoms=[
            SymptomItem(symptom="fever", duration="2 days", severity="moderate", flags=[]),
            SymptomItem(symptom="cough", duration="2 days", severity="moderate", flags=[]),
        ],
    )
    await triage_service.case_repo.create(case)

    assessment = await triage_service.assess_case("case_fever")

    assert assessment.is_emergency is False
    assert assessment.care_category == CareCategory.NURSE
    assert assessment.urgency == UrgencyLevel.SAME_DAY
    # Must follow minimal follow-up constraint (0 to 2 max questions)
    assert len(assessment.follow_up_questions) <= 2
