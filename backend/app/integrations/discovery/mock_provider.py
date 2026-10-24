from typing import List
from datetime import datetime, timezone
from app.domain.models import CaregiverProfile
from app.domain.enums import CareCategory, VerificationStatus
from app.schemas.caregiver import CaregiverSearchCriteria
from app.integrations.discovery.base import ICaregiverDiscoveryProvider


class MockCaregiverDiscoveryProvider(ICaregiverDiscoveryProvider):
    """
    Mock discovery provider supplying realistic caregiver profile fixtures
    for local development and deterministic testing.
    Provenance explicitly indicates mock data.
    """

    MOCK_FIXTURES: List[CaregiverProfile] = [
        # Nurses (Delhi NCR)
        CaregiverProfile(
            id="cg_nurse_001",
            name="Ritu Sharma",
            care_category=CareCategory.NURSE,
            skills=["fever", "iv_infusion", "wound_dressing", "vital_monitoring", "geriatric_care"],
            qualifications=["B.Sc Nursing (AIIMS Delhi)", "BLS Certified"],
            verification_status=VerificationStatus.VERIFIED,
            languages=["Hindi", "English", "Hinglish"],
            latitude=28.6350,
            longitude=77.2200,  # ~0.5 km from Connaught Place
            address="Barakhamba Road, Connaught Place, New Delhi",
            rating=4.9,
            total_visits=142,
            available_slots=["today_2pm", "today_4pm", "same_day"],
            source_url="https://mock-fixtures.sva.ai/caregivers/cg_nurse_001",
            discovery_timestamp=datetime.now(timezone.utc),
            provenance="mock_development_fixtures",
        ),
        CaregiverProfile(
            id="cg_nurse_002",
            name="Dr. Anil Verma",
            care_category=CareCategory.NURSE,
            skills=["fever", "cough", "abdominal_pain", "vital_monitoring", "post_op_care"],
            qualifications=["GNM Nursing", "Infection Control Specialist"],
            verification_status=VerificationStatus.VERIFIED,
            languages=["Hindi", "Punjabi", "English"],
            latitude=28.6450,
            longitude=77.2100,  # ~1.8 km from Connaught Place
            address="Karol Bagh, New Delhi",
            rating=4.8,
            total_visits=98,
            available_slots=["same_day", "today_3pm"],
            source_url="https://mock-fixtures.sva.ai/caregivers/cg_nurse_002",
            discovery_timestamp=datetime.now(timezone.utc),
            provenance="mock_development_fixtures",
        ),
        CaregiverProfile(
            id="cg_nurse_003",
            name="Pooja Mukherjee",
            care_category=CareCategory.NURSE,
            skills=["fever", "iv_infusion", "pediatric_nursing", "vomiting"],
            qualifications=["B.Sc Nursing (WBNC)", "Critical Care Cert"],
            verification_status=VerificationStatus.VERIFIED,
            languages=["Bengali", "Hindi", "English"],
            latitude=28.6150,
            longitude=77.2300,  # ~2.5 km from Connaught Place
            address="Pragati Maidan, New Delhi",
            rating=4.7,
            total_visits=64,
            available_slots=["same_day", "today_5pm"],
            source_url="https://mock-fixtures.sva.ai/caregivers/cg_nurse_003",
            discovery_timestamp=datetime.now(timezone.utc),
            provenance="mock_development_fixtures",
        ),
        CaregiverProfile(
            id="cg_nurse_004",
            name="Sunita Rani",
            care_category=CareCategory.NURSE,
            skills=["vital_monitoring", "wound_dressing", "elderly_care"],
            qualifications=["ANM Nursing"],
            verification_status=VerificationStatus.VERIFIED,
            languages=["Hindi"],
            latitude=28.6700,
            longitude=77.2100,  # ~4.5 km away
            address="Civil Lines, Delhi",
            rating=4.3,
            total_visits=35,
            available_slots=["same_day"],
            source_url="https://mock-fixtures.sva.ai/caregivers/cg_nurse_004",
            discovery_timestamp=datetime.now(timezone.utc),
            provenance="mock_development_fixtures",
        ),
        CaregiverProfile(
            id="cg_nurse_005",
            name="Kavita Nair",
            care_category=CareCategory.NURSE,
            skills=["fever", "iv_infusion", "wound_dressing"],
            qualifications=["B.Sc Nursing"],
            verification_status=VerificationStatus.VERIFIED,
            languages=["Malayalam", "English", "Hindi"],
            latitude=28.5800,
            longitude=77.2200,  # ~5.7 km away
            address="Lajpat Nagar, New Delhi",
            rating=4.6,
            total_visits=82,
            available_slots=["today_4pm", "same_day"],
            source_url="https://mock-fixtures.sva.ai/caregivers/cg_nurse_005",
            discovery_timestamp=datetime.now(timezone.utc),
            provenance="mock_development_fixtures",
        ),
        CaregiverProfile(
            id="cg_nurse_006",
            name="Deepak Joshi",
            care_category=CareCategory.NURSE,
            skills=["vital_monitoring", "elderly_care"],
            qualifications=["GNM"],
            verification_status=VerificationStatus.VERIFIED,
            languages=["Hindi"],
            latitude=28.6300,
            longitude=77.2100,
            address="Pahar Ganj, New Delhi",
            rating=4.1,
            total_visits=20,
            available_slots=["same_day"],
            source_url="https://mock-fixtures.sva.ai/caregivers/cg_nurse_006",
            discovery_timestamp=datetime.now(timezone.utc),
            provenance="mock_development_fixtures",
        ),
        # Far-away nurse for testing distance exclusion (>30km)
        CaregiverProfile(
            id="cg_nurse_distant",
            name="Faridabad Nurse Priya",
            care_category=CareCategory.NURSE,
            skills=["fever", "vital_monitoring"],
            qualifications=["GNM"],
            verification_status=VerificationStatus.VERIFIED,
            languages=["Hindi"],
            latitude=28.2500,  # ~45 km away from Central Delhi
            longitude=77.3000,
            address="Sector 15, Faridabad, Haryana",
            rating=4.9,
            total_visits=50,
            available_slots=["same_day"],
            source_url="https://mock-fixtures.sva.ai/caregivers/cg_nurse_distant",
            discovery_timestamp=datetime.now(timezone.utc),
            provenance="mock_development_fixtures",
        ),
        # Unverified nurse for testing verification exclusion
        CaregiverProfile(
            id="cg_nurse_unverified",
            name="Unverified Applicant",
            care_category=CareCategory.NURSE,
            skills=["fever", "wound_dressing"],
            qualifications=["Pending Verification"],
            verification_status=VerificationStatus.UNVERIFIED,
            languages=["Hindi"],
            latitude=28.6320,
            longitude=77.2170,
            address="Near CP, New Delhi",
            rating=3.0,
            total_visits=1,
            available_slots=["same_day"],
            source_url="https://mock-fixtures.sva.ai/caregivers/cg_nurse_unverified",
            discovery_timestamp=datetime.now(timezone.utc),
            provenance="mock_development_fixtures",
        ),
        # Nurse with NO availability slots (for testing missing availability)
        CaregiverProfile(
            id="cg_nurse_no_slots",
            name="Busy Nurse Rekha",
            care_category=CareCategory.NURSE,
            skills=["fever", "iv_infusion"],
            qualifications=["B.Sc Nursing"],
            verification_status=VerificationStatus.VERIFIED,
            languages=["Hindi"],
            latitude=28.6310,
            longitude=77.2180,
            address="Janpath, New Delhi",
            rating=4.8,
            total_visits=110,
            available_slots=[],  # Empty availability
            source_url="https://mock-fixtures.sva.ai/caregivers/cg_nurse_no_slots",
            discovery_timestamp=datetime.now(timezone.utc),
            provenance="mock_development_fixtures",
        ),
        # Paramedics
        CaregiverProfile(
            id="cg_paramedic_001",
            name="Vikram Singh",
            care_category=CareCategory.PARAMEDIC,
            skills=["trauma_stabilization", "fracture_trauma", "splinting", "first_aid", "ambulance_transport"],
            qualifications=["Diploma in Emergency Medical Services", "ACLS Provider"],
            verification_status=VerificationStatus.VERIFIED,
            languages=["Hindi", "English"],
            latitude=28.6280,
            longitude=77.2150,
            address="Mandi House, New Delhi",
            rating=4.9,
            total_visits=210,
            available_slots=["immediate", "same_day"],
            source_url="https://mock-fixtures.sva.ai/caregivers/cg_paramedic_001",
            discovery_timestamp=datetime.now(timezone.utc),
            provenance="mock_development_fixtures",
        ),
        CaregiverProfile(
            id="cg_paramedic_002",
            name="Rajesh Rawat",
            care_category=CareCategory.PARAMEDIC,
            skills=["trauma_stabilization", "fracture_trauma", "cpr", "wound_management"],
            qualifications=["B.Sc Paramedical Technology"],
            verification_status=VerificationStatus.VERIFIED,
            languages=["Hindi", "Punjabi"],
            latitude=28.6400,
            longitude=77.2000,
            address="Pusa Road, New Delhi",
            rating=4.7,
            total_visits=89,
            available_slots=["same_day"],
            source_url="https://mock-fixtures.sva.ai/caregivers/cg_paramedic_002",
            discovery_timestamp=datetime.now(timezone.utc),
            provenance="mock_development_fixtures",
        ),
        # GP Teleconsults
        CaregiverProfile(
            id="cg_doctor_001",
            name="Dr. Sneha Roy",
            care_category=CareCategory.GP_TELECONSULT,
            skills=["fever", "cough", "headache", "anorexia_loss_of_appetite", "teleconsultation", "prescription"],
            qualifications=["MBBS (Lady Hardinge Medical College)"],
            verification_status=VerificationStatus.VERIFIED,
            languages=["Hindi", "Bengali", "English"],
            latitude=28.6300,
            longitude=77.2160,
            address="Telehealth Hub Delhi",
            rating=4.9,
            total_visits=520,
            available_slots=["same_day", "immediate"],
            source_url="https://mock-fixtures.sva.ai/caregivers/cg_doctor_001",
            discovery_timestamp=datetime.now(timezone.utc),
            provenance="mock_development_fixtures",
        ),
    ]

    def __init__(self, should_fail: bool = False):
        self.should_fail = should_fail

    async def discover_caregivers(self, criteria: CaregiverSearchCriteria) -> List[CaregiverProfile]:
        if self.should_fail:
            from app.core.exceptions import DiscoveryException
            raise DiscoveryException("Simulated external discovery service timeout or connection failure.")

        # Filter by care_category if matching
        results = [
            p.model_copy(deep=True)
            for p in self.MOCK_FIXTURES
            if p.care_category == criteria.care_category
        ]
        return results
