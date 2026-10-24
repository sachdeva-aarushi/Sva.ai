import pytest
from datetime import datetime, timezone
from app.algorithms.matching_engine import CaregiverMatchingEngine
from app.domain.models import CaregiverProfile, PatientCase, SymptomItem
from app.domain.enums import CareCategory, VerificationStatus, IntakeChannel


@pytest.fixture
def matching_engine():
    return CaregiverMatchingEngine(
        weight_skill=0.35,
        weight_distance=0.25,
        weight_availability=0.20,
        weight_language=0.10,
        weight_rating=0.10,
        max_service_radius_km=30.0,
    )


def test_mandatory_eligibility_care_category_mismatch(matching_engine, sample_patient_case):
    # Caregiver is a PARAMEDIC, but case requests NURSE
    paramedic = CaregiverProfile(
        id="cg_paramedic",
        name="Paramedic Vikram",
        care_category=CareCategory.PARAMEDIC,
        skills=["trauma", "splinting"],
        latitude=28.6315,
        longitude=77.2167,
        address="Central Delhi",
        rating=4.9,
        available_slots=["same_day"],
        verification_status=VerificationStatus.VERIFIED,
    )

    candidate = matching_engine.score_candidate(
        caregiver=paramedic,
        target_category=CareCategory.NURSE,
        patient_case=sample_patient_case,
    )

    assert candidate.eligible is False
    assert any("Care category mismatch" in r for r in candidate.exclusion_reasons)
    assert candidate.overall_score == 0.0


def test_mandatory_eligibility_distance_exceeded(matching_engine, sample_patient_case):
    # Caregiver is located 80 km away (far outside 30 km radius)
    far_nurse = CaregiverProfile(
        id="cg_far_nurse",
        name="Far Away Nurse",
        care_category=CareCategory.NURSE,
        skills=["fever", "vital_monitoring"],
        latitude=29.3500,  # ~80 km away
        longitude=77.2167,
        address="Distant Town",
        rating=4.8,
        available_slots=["same_day"],
        verification_status=VerificationStatus.VERIFIED,
    )

    candidate = matching_engine.score_candidate(
        caregiver=far_nurse,
        target_category=CareCategory.NURSE,
        patient_case=sample_patient_case,
        max_radius_km=30.0,
    )

    assert candidate.eligible is False
    assert any("exceeds maximum service radius" in r for r in candidate.exclusion_reasons)
    assert candidate.overall_score == 0.0


def test_mandatory_eligibility_unverified_caregiver(matching_engine, sample_patient_case):
    unverified_nurse = CaregiverProfile(
        id="cg_unverified",
        name="Unverified Nurse",
        care_category=CareCategory.NURSE,
        skills=["fever"],
        latitude=28.6315,
        longitude=77.2167,
        address="Near CP",
        rating=4.0,
        available_slots=["same_day"],
        verification_status=VerificationStatus.UNVERIFIED,
    )

    candidate = matching_engine.score_candidate(
        caregiver=unverified_nurse,
        target_category=CareCategory.NURSE,
        patient_case=sample_patient_case,
    )

    assert candidate.eligible is False
    assert any("unverified" in r.lower() for r in candidate.exclusion_reasons)


def test_strict_availability_scoring(matching_engine, sample_patient_case):
    # Missing availability must strictly yield 0.0 availability score!
    no_slot_nurse = CaregiverProfile(
        id="cg_no_slots",
        name="Nurse Without Slots",
        care_category=CareCategory.NURSE,
        skills=["fever"],
        latitude=28.6315,
        longitude=77.2167,
        address="CP",
        rating=4.5,
        available_slots=[],  # Empty!
        verification_status=VerificationStatus.VERIFIED,
    )

    candidate = matching_engine.score_candidate(
        caregiver=no_slot_nurse,
        target_category=CareCategory.NURSE,
        patient_case=sample_patient_case,
    )

    assert candidate.eligible is True
    assert candidate.score_breakdown.availability_score == 0.0


def test_language_compatibility(matching_engine, sample_patient_case):
    # Hindi patient matching Hindi nurse
    hindi_nurse = CaregiverProfile(
        id="cg_hindi",
        name="Hindi Nurse",
        care_category=CareCategory.NURSE,
        skills=["fever"],
        languages=["Hindi"],
        latitude=28.6315,
        longitude=77.2167,
        address="CP",
        rating=4.5,
        available_slots=["same_day"],
        verification_status=VerificationStatus.VERIFIED,
    )
    c1 = matching_engine.score_candidate(hindi_nurse, CareCategory.NURSE, sample_patient_case)
    assert c1.score_breakdown.language_match == 1.0

    # Tamil-only nurse matching Hindi patient
    tamil_nurse = CaregiverProfile(
        id="cg_tamil",
        name="Tamil Nurse",
        care_category=CareCategory.NURSE,
        skills=["fever"],
        languages=["Tamil"],
        latitude=28.6315,
        longitude=77.2167,
        address="CP",
        rating=4.5,
        available_slots=["same_day"],
        verification_status=VerificationStatus.VERIFIED,
    )
    c2 = matching_engine.score_candidate(tamil_nurse, CareCategory.NURSE, sample_patient_case)
    assert c2.score_breakdown.language_match == 0.0


def test_deterministic_ranking_order(matching_engine, sample_patient_case):
    # Create 3 eligible nurses at different distances and ratings
    nurse_close_high_rated = CaregiverProfile(
        id="cg_1",
        name="Close Star Nurse",
        care_category=CareCategory.NURSE,
        skills=["fever", "cough"],
        languages=["Hindi"],
        latitude=28.6320,  # ~0.1 km
        longitude=77.2170,
        address="Barakhamba",
        rating=5.0,
        available_slots=["same_day"],
        verification_status=VerificationStatus.VERIFIED,
    )
    nurse_med = CaregiverProfile(
        id="cg_2",
        name="Medium Distance Nurse",
        care_category=CareCategory.NURSE,
        skills=["fever"],
        languages=["Hindi"],
        latitude=28.6700,  # ~4.5 km
        longitude=77.2100,
        address="Civil Lines",
        rating=4.2,
        available_slots=["same_day"],
        verification_status=VerificationStatus.VERIFIED,
    )
    nurse_far = CaregiverProfile(
        id="cg_3",
        name="Far Nurse",
        care_category=CareCategory.NURSE,
        skills=["vital_monitoring"],
        languages=["English"],
        latitude=28.8000,  # ~18 km
        longitude=77.2100,
        address="North Delhi",
        rating=3.5,
        available_slots=["same_day"],
        verification_status=VerificationStatus.VERIFIED,
    )

    ranked = matching_engine.rank_candidates(
        caregivers=[nurse_far, nurse_close_high_rated, nurse_med],
        target_category=CareCategory.NURSE,
        patient_case=sample_patient_case,
    )

    assert ranked[0].caregiver.id == "cg_1"
    assert ranked[1].caregiver.id == "cg_2"
    assert ranked[2].caregiver.id == "cg_3"
    assert ranked[0].overall_score > ranked[1].overall_score > ranked[2].overall_score
    assert len(ranked[0].match_explanation) > 10


def test_empty_candidates_returns_empty_list(matching_engine, sample_patient_case):
    ranked = matching_engine.rank_candidates(
        caregivers=[],
        target_category=CareCategory.NURSE,
        patient_case=sample_patient_case,
    )
    assert ranked == []
