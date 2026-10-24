import pytest
from app.services.intake_service import IntakeService
from app.repositories.in_memory import InMemoryPatientCaseRepository
from app.integrations.ai.fallback_extractor import DeterministicSymptomExtractor
from app.schemas.intake import IntakeCreateRequest, IntakeUpdateRequest
from app.domain.enums import IntakeChannel


@pytest.fixture
def intake_service():
    case_repo = InMemoryPatientCaseRepository()
    extractor = DeterministicSymptomExtractor()
    return IntakeService(case_repo=case_repo, symptom_extractor=extractor)


@pytest.mark.asyncio
async def test_intake_creation_and_phone_masking(intake_service):
    req = IntakeCreateRequest(
        channel=IntakeChannel.VOICE_CALL,
        patient_name="Sita Devi",
        patient_age=68,
        patient_phone="9876543210",
        city="Delhi",
        location_address="Connaught Place, New Delhi",
        preferred_language="Hindi",
        symptom_text="Kal raat se pet mein dard hai aur ulti ho rahi hai",
    )

    case = await intake_service.create_case(req)

    assert case.id.startswith("case_")
    # Sensitive phone should be masked
    assert case.patient_phone == "+91-XXXXX-3210"
    # Extracted symptoms should have stomach pain and vomiting
    sym_names = [s.symptom for s in case.extracted_symptoms]
    assert "abdominal_pain" in sym_names
    assert "vomiting" in sym_names
    assert any("since last night" in (s.duration or "") for s in case.extracted_symptoms)


@pytest.mark.asyncio
async def test_intake_city_default_coordinates(intake_service):
    # When coordinates are not supplied, city defaults should apply
    req = IntakeCreateRequest(
        city="Mumbai",
        location_address="Bandra West",
        latitude=None,
        longitude=None,
        symptom_text="fever and body ache",
    )
    case = await intake_service.create_case(req)
    assert case.latitude == 19.0760
    assert case.longitude == 72.8777


@pytest.mark.asyncio
async def test_intake_update_case(intake_service):
    req = IntakeCreateRequest(
        city="Delhi",
        location_address="Lajpat Nagar",
        symptom_text="fever",
    )
    case = await intake_service.create_case(req)

    update_req = IntakeUpdateRequest(patient_name="Updated Name", patient_age=45)
    updated = await intake_service.update_case(case.id, update_req)

    assert updated.patient_name == "Updated Name"
    assert updated.patient_age == 45
