import sys
import os
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

# Add backend directory to sys.path so 'app' can be imported directly
backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

from app.main import app
from app.api.deps import Container
from app.domain.models import PatientCase, SymptomItem, CaregiverProfile
from app.domain.enums import CareCategory, VerificationStatus, IntakeChannel
from datetime import datetime, timezone


@pytest.fixture
def fresh_container():
    """Returns an isolated Container instance with clean in-memory repositories."""
    return Container()


@pytest.fixture
def sample_patient_case():
    return PatientCase(
        id="case_test_101",
        channel=IntakeChannel.VOICE_CALL,
        patient_name="Daadi Devi",
        patient_age=72,
        patient_gender="Female",
        patient_phone="+91-XXXXX-1234",
        city="Delhi",
        location_address="Connaught Place, New Delhi",
        latitude=28.6315,
        longitude=77.2167,
        preferred_language="Hindi",
        symptom_text="Meri dadi ko do din se tez bukhar hai aur khansi bhi ho rahi hai",
        extracted_symptoms=[
            SymptomItem(symptom="fever", duration="2 days", severity="moderate", flags=[]),
            SymptomItem(symptom="cough", duration="2 days", severity="moderate", flags=[]),
        ],
        scheduling_preference="same_day",
        care_category_preference=CareCategory.NURSE,
    )


@pytest.fixture
def emergency_patient_case():
    return PatientCase(
        id="case_test_emergency",
        channel=IntakeChannel.VOICE_CALL,
        patient_name="Ramesh Kumar",
        patient_age=65,
        patient_gender="Male",
        patient_phone="+91-XXXXX-9999",
        city="Delhi",
        location_address="Karol Bagh, New Delhi",
        latitude=28.6450,
        longitude=77.2100,
        preferred_language="Hindi",
        symptom_text="Seene mein bahut tez dard ho raha hai aur paseena aa raha hai",
        extracted_symptoms=[
            SymptomItem(symptom="chest_pain", duration="1 hour", severity="severe", flags=["RED_FLAG"]),
            SymptomItem(symptom="diaphoresis_sweating", duration="1 hour", severity="severe", flags=["RED_FLAG"]),
        ],
        scheduling_preference="immediate",
    )


@pytest_asyncio.fixture
async def async_client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client
