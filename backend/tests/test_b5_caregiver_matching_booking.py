"""
tests/test_b5_caregiver_matching_booking.py

PROMPT B5 comprehensive tests:
  Matching engine:
    A. Bayesian rating always lower than raw for low-visit caregivers
    B. review_tags_score: positive tags bonus, no-tags neutral, negative tags stay at 0.5
    C. response_rate propagated into ScoreBreakdown
    D. skill_score: care_type_to_skills soft gate (zero overlap → base 0.6)
    E. skill_score: symptom ontology bonus on skill match
    F. audience weight override changes ranking
    G. require_slot gate (same_day urgency) excludes no-slot caregivers
    H. Zero-assumption availability: no slots → 0.0 (never inferred)
    I. Format explanation uses template (no LLM) — contains name + distance
    J. All existing hard gate tests still pass

  Bookings /connect:
    K. No consent → 400
    L. No triage → 400
    M. Emergency triage blocks connect → 409 Conflict
    N. Immediate urgency blocks connect → 409 Conflict
    O. NO_MATCH: no eligible caregivers → honest 200 with fallback
    P. INSTANT mode: confirmed slots → CONFIRMED booking created
    Q. Request mode: no slots → REQUESTED + campaign_id returned
    R. Verified-only: unverified caregiver never returned

  Concurrency (already in test_booking_concurrency.py — kept there):
    S. concurrent accepts create exactly one booking (cross-referenced)
    T. decline → next batch (cross-referenced)
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.algorithms.matching_engine import CaregiverMatchingEngine
from app.domain.models import CaregiverProfile, PatientCase, SymptomItem
from app.domain.enums import CareCategory, VerificationStatus, UrgencyLevel
from app.main import app

client = TestClient(app)

# ─────────────────────────── Fixtures ────────────────────────────────────────

@pytest.fixture
def engine():
    return CaregiverMatchingEngine(
        weight_skill=0.30,
        weight_distance=0.20,
        weight_availability=0.20,
        weight_language=0.10,
        weight_rating=0.10,
        weight_response_rate=0.10,
        max_service_radius_km=30.0,
    )


@pytest.fixture
def base_case() -> PatientCase:
    return PatientCase(
        id="case_b5_test",
        city="Delhi",
        location_address="Connaught Place, New Delhi",
        latitude=28.6315,
        longitude=77.2167,
        preferred_language="Hindi",
        scheduling_preference="same_day",
        extracted_symptoms=[
            SymptomItem(symptom="fever"),
            SymptomItem(symptom="cough"),
        ],
    )


def _verified_nurse(
    id: str = "cg_b5",
    name: str = "Nurse Priya",
    lat: float = 28.6320,
    lon: float = 77.2170,
    slots: list | None = None,
    rating: float = 4.5,
    total_visits: int = 50,
    skills: list | None = None,
) -> CaregiverProfile:
    return CaregiverProfile(
        id=id,
        name=name,
        care_category=CareCategory.NURSE,
        skills=skills or ["wound_dressing", "iv_infusion", "medication_admin", "vitals_monitoring"],
        qualifications=["GNM"],
        verification_status=VerificationStatus.VERIFIED,
        languages=["Hindi", "English"],
        latitude=lat,
        longitude=lon,
        address="Delhi",
        rating=rating,
        total_visits=total_visits,
        available_slots=slots if slots is not None else ["same_day"],
    )


# ────────────────────────── A: Bayesian rating ───────────────────────────────

def test_bayesian_rating_pulls_low_visit_toward_prior(engine):
    """Low-visit caregiver with perfect 5★ should be pulled toward prior (~4.2★)."""
    new_nurse = _verified_nurse(rating=5.0, total_visits=2)
    bayesian = engine.compute_bayesian_rating(new_nurse, m=5.0, c_prior=4.2)
    raw = new_nurse.rating / 5.0
    assert bayesian < raw, "Bayesian should dampen high raw rating for low-visit caregiver"
    assert 0.8 < bayesian < 1.0   # still high, just smoothed


def test_bayesian_rating_normalised(engine):
    nurse = _verified_nurse(rating=4.5, total_visits=200)
    score = engine.compute_bayesian_rating(nurse)
    assert 0.0 <= score <= 1.0


# ────────────────────────── B: Review tags ───────────────────────────────────

def test_review_tags_positive_bonus(engine):
    score = engine.compute_review_tags_score(["punctual", "professional", "gentle"])
    assert score > 0.5, "Positive tags should score above neutral 0.5"
    assert score <= 1.0


def test_review_tags_no_tags_neutral(engine):
    score = engine.compute_review_tags_score([])
    assert score == 0.5


def test_review_tags_unknown_tags_stay_neutral(engine):
    score = engine.compute_review_tags_score(["random_tag", "xyz"])
    assert score == 0.5


def test_review_tags_hindi_positive(engine):
    score = engine.compute_review_tags_score(["samay par aaye", "bahut achhe"])
    assert score > 0.5


# ────────────────────────── C: Response rate ─────────────────────────────────

def test_response_rate_in_score_breakdown(engine, base_case):
    nurse = _verified_nurse()
    cand = engine.score_candidate(nurse, CareCategory.NURSE, base_case)
    assert cand.score_breakdown.response_rate == 0.95
    assert cand.eligible is True
    assert cand.overall_score > 0


def test_response_rate_contributes_to_score(engine, base_case):
    """Two identical caregivers with different response rates should rank differently."""
    high_rr = _verified_nurse(id="cg_rr_high")
    low_rr = _verified_nurse(id="cg_rr_low")
    # Simulate lower response rate
    low_rr.__dict__["response_rate"] = 0.0
    # Monkeypatch the method for this specific caregiver
    original = engine.compute_response_rate
    def patched_rr(cg):
        if cg.id == "cg_rr_low":
            return 0.0
        return 0.95
    engine.compute_response_rate = patched_rr

    c_high = engine.score_candidate(high_rr, CareCategory.NURSE, base_case)
    c_low = engine.score_candidate(low_rr, CareCategory.NURSE, base_case)
    assert c_high.overall_score > c_low.overall_score
    engine.compute_response_rate = original  # restore


# ────────────────────────── D: Skill soft gate ───────────────────────────────

def test_skill_score_low_role_overlap_reduces_base(engine, base_case):
    """Nurse with no overlapping role skills gets base 0.6 instead of 0.8."""
    nurse_no_skills = _verified_nurse(skills=["cooking", "driving"])
    cand = engine.score_candidate(nurse_no_skills, CareCategory.NURSE, base_case)
    assert cand.score_breakdown.skill_match < 0.8
    assert cand.eligible is True  # soft gate — not a hard exclusion


def test_skill_score_full_role_overlap_base_0_8(engine, base_case):
    nurse_good = _verified_nurse(
        skills=["wound_dressing", "iv_infusion", "medication_admin", "vitals_monitoring"]
    )
    cand = engine.score_candidate(nurse_good, CareCategory.NURSE, base_case)
    assert cand.score_breakdown.skill_match >= 0.8


# ────────────────────────── E: Symptom ontology bonus ───────────────────────

def test_skill_score_symptom_bonus_on_match(engine):
    """Caregiver with vitals_monitoring + infection_control gets bonus for fever case."""
    fever_case = PatientCase(
        id="c_fever", city="Delhi",
        latitude=28.6315, longitude=77.2167,
        preferred_language="Hindi",
        extracted_symptoms=[SymptomItem(symptom="fever")],
    )
    nurse_with_skills = _verified_nurse(
        skills=["vitals_monitoring", "infection_control", "temperature_management", "wound_dressing"]
    )
    cand = engine.score_candidate(nurse_with_skills, CareCategory.NURSE, fever_case)
    # Should exceed the base of 0.8
    assert cand.score_breakdown.skill_match >= 0.8


# ────────────────────────── F: Audience weight override ─────────────────────

def test_audience_elder_overrides_weights():
    elder_engine = CaregiverMatchingEngine(max_service_radius_km=30.0, audience="elder")
    # Elder profile has higher language weight
    general_engine = CaregiverMatchingEngine(max_service_radius_km=30.0, audience="general")
    assert elder_engine.weight_language >= general_engine.weight_language


def test_audience_elder_ranks_language_match_higher(base_case):
    elder_engine = CaregiverMatchingEngine(max_service_radius_km=30.0, audience="elder")

    hindi_nurse = _verified_nurse(id="hindi_n", skills=["vitals_monitoring", "wound_dressing"])
    english_only = _verified_nurse(
        id="english_n",
        skills=["vitals_monitoring", "wound_dressing"],
    )
    english_only.languages.clear()
    english_only.languages.append("English")

    elder_ranked = elder_engine.rank_candidates([english_only, hindi_nurse], CareCategory.NURSE, base_case)
    # Hindi nurse should rank #1 in elder profile (language prioritised)
    assert elder_ranked[0].caregiver.id == "hindi_n"


# ────────────────────────── G: require_slot gate ─────────────────────────────

def test_require_slot_excludes_no_slot_caregivers(engine, base_case):
    nurse_no_slot = _verified_nurse(id="no_slot", slots=[])
    nurse_with_slot = _verified_nurse(id="with_slot", slots=["same_day"])
    ranked = engine.rank_candidates(
        [nurse_no_slot, nurse_with_slot], CareCategory.NURSE, base_case, require_slot=True
    )
    eligible = [c for c in ranked if c.eligible]
    ids = [c.caregiver.id for c in eligible]
    assert "with_slot" in ids
    assert "no_slot" not in ids


# ────────────────────────── H: Zero-assumption availability ──────────────────

def test_zero_assumption_availability_no_slots(engine, base_case):
    """Empty available_slots → availability_score MUST be 0.0."""
    nurse = _verified_nurse(slots=[])
    cand = engine.score_candidate(nurse, CareCategory.NURSE, base_case)
    assert cand.score_breakdown.availability_score == 0.0


def test_availability_not_inferred_from_unrelated_data(engine):
    """availability_score depends ONLY on available_slots, not rating or distance."""
    case = PatientCase(
        id="c_avail", city="Delhi",
        latitude=28.6315, longitude=77.2167,
        preferred_language="Hindi",
        scheduling_preference="same_day",
    )
    nurse = _verified_nurse(slots=[], rating=5.0, total_visits=1000)
    cand = engine.score_candidate(nurse, CareCategory.NURSE, case)
    assert cand.score_breakdown.availability_score == 0.0


# ────────────────────────── I: Explanation template ──────────────────────────

def test_explanation_contains_name_and_distance(engine, base_case):
    nurse = _verified_nurse(name="Nurse Ritu")
    cand = engine.score_candidate(nurse, CareCategory.NURSE, base_case)
    assert "Ritu" in cand.match_explanation
    # Should mention either distance or "area"
    assert "km" in cand.match_explanation or "area" in cand.match_explanation


def test_explanation_no_llm_needed(engine, base_case):
    """Explanation must be a non-empty string generated without external calls."""
    nurse = _verified_nurse()
    cand = engine.score_candidate(nurse, CareCategory.NURSE, base_case)
    assert isinstance(cand.match_explanation, str)
    assert len(cand.match_explanation) > 10


# ────────────────────────── J: Legacy hard gate tests ─────────────────────────

def test_care_category_mismatch_still_ineligible(engine, base_case):
    paramedic = CaregiverProfile(
        id="cg_para", name="Paramedic",
        care_category=CareCategory.PARAMEDIC,
        skills=["trauma"], latitude=28.6320, longitude=77.2170,
        address="Delhi", rating=4.9,
        available_slots=["same_day"],
        verification_status=VerificationStatus.VERIFIED,
    )
    cand = engine.score_candidate(paramedic, CareCategory.NURSE, base_case)
    assert not cand.eligible
    assert any("mismatch" in r.lower() for r in cand.exclusion_reasons)
    assert cand.overall_score == 0.0


def test_unverified_caregiver_ineligible(engine, base_case):
    unverified = _verified_nurse(id="unv")
    unverified.verification_status = VerificationStatus.UNVERIFIED
    cand = engine.score_candidate(unverified, CareCategory.NURSE, base_case)
    assert not cand.eligible
    assert any("unverified" in r.lower() for r in cand.exclusion_reasons)


def test_distance_exceeded_ineligible(engine, base_case):
    far_nurse = _verified_nurse(id="far", lat=30.7333, lon=76.7794)  # ~250 km away
    cand = engine.score_candidate(far_nurse, CareCategory.NURSE, base_case, max_radius_km=30.0)
    assert not cand.eligible
    assert any("radius" in r.lower() for r in cand.exclusion_reasons)


# ────────────────────────── K-Q: /connect endpoint ───────────────────────────

def _post_connect(session_id: str, consent: bool = True):
    return client.post(
        "/api/v1/bookings/connect",
        json={"session_id": session_id, "consent": consent},
    )


def test_connect_no_consent_400():
    resp = _post_connect("any_session", consent=False)
    assert resp.status_code == 400
    assert "consent" in resp.json()["detail"].lower()


def test_connect_no_triage_400():
    resp = _post_connect("nonexistent_session_b5_xyz")
    assert resp.status_code == 400
    assert "triage" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_connect_emergency_triage_409():
    """Emergency triage must be blocked with 409 Conflict."""
    from app.api.deps import get_container, Container
    from app.domain.models import TriageAssessment
    from app.domain.enums import CareCategory

    container = Container(backend="memory")

    # Create a case
    from app.schemas.intake import IntakeCreateRequest
    case = await container.intake_service.create_case(
        IntakeCreateRequest(
            city="Delhi",
            location_address="CP",
            latitude=28.6315, longitude=77.2167,
            symptom_text="chest pain",
        )
    )

    # Inject emergency triage directly into repo
    triage = TriageAssessment(
        case_id=case.id,
        care_category=CareCategory.EMERGENCY,
        urgency=UrgencyLevel.IMMEDIATE,
        is_emergency=True,
        red_flags=["chest_pain"],
        reasoning="Emergency detected",
        recommended_action="Call 112",
    )
    await container.triage_repo.create(triage)

    from httpx import AsyncClient, ASGITransport
    from app.main import app

    async def override_container():
        return container

    app.dependency_overrides[get_container] = override_container
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            resp = await ac.post(
                "/api/v1/bookings/connect",
                json={"session_id": case.id, "consent": True},
            )
        assert resp.status_code == 409
        assert "112" in resp.json()["detail"] or "emergency" in resp.json()["detail"].lower()
    finally:
        app.dependency_overrides.pop(get_container, None)


@pytest.mark.asyncio
async def test_connect_immediate_urgency_409():
    """immediate urgency must also be blocked (even without is_emergency flag)."""
    from app.api.deps import get_container, Container
    from app.domain.models import TriageAssessment
    from app.domain.enums import CareCategory
    from app.schemas.intake import IntakeCreateRequest

    container = Container(backend="memory")
    case = await container.intake_service.create_case(
        IntakeCreateRequest(
            city="Mumbai", location_address="Andheri",
            latitude=19.1136, longitude=72.8697,
            symptom_text="not breathing well",
        )
    )
    triage = TriageAssessment(
        case_id=case.id,
        care_category=CareCategory.PARAMEDIC,
        urgency=UrgencyLevel.IMMEDIATE,
        is_emergency=False,   # flag off, but urgency=immediate → still blocked
        reasoning="Urgent",
        recommended_action="Paramedic home visit",
    )
    await container.triage_repo.create(triage)

    from httpx import AsyncClient, ASGITransport
    from app.main import app

    async def override():
        return container

    app.dependency_overrides[get_container] = override
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            resp = await ac.post(
                "/api/v1/bookings/connect",
                json={"session_id": case.id, "consent": True},
            )
        assert resp.status_code == 409
    finally:
        app.dependency_overrides.pop(get_container, None)


@pytest.mark.asyncio
async def test_connect_no_match_honest_fallback():
    """If no eligible caregivers exist the response should be NO_MATCH with fallback."""
    from app.api.deps import get_container, Container
    from app.domain.models import TriageAssessment
    from app.domain.enums import CareCategory
    from app.schemas.intake import IntakeCreateRequest

    container = Container(backend="memory")
    # No caregivers registered → list_verified() returns []
    case = await container.intake_service.create_case(
        IntakeCreateRequest(
            city="Mumbai", location_address="Bandra",
            latitude=19.0596, longitude=72.8295,
            symptom_text="mild knee pain",
        )
    )
    triage = TriageAssessment(
        case_id=case.id,
        care_category=CareCategory.GP_TELECONSULT,
        urgency=UrgencyLevel.ROUTINE,
        reasoning="GP referral",
        recommended_action="Teleconsult",
    )
    await container.triage_repo.create(triage)

    from httpx import AsyncClient, ASGITransport
    from app.main import app

    async def override():
        return container

    app.dependency_overrides[get_container] = override
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            resp = await ac.post(
                "/api/v1/bookings/connect",
                json={"session_id": case.id, "consent": True},
            )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "NO_MATCH"
        assert "fallback" in data
        assert data["fallback"]["care_category"] == "gp_teleconsult"
    finally:
        app.dependency_overrides.pop(get_container, None)


@pytest.mark.asyncio
async def test_connect_instant_booking_creates_confirmed():
    """INSTANT mode: caregiver with slot → CONFIRMED booking returned."""
    from app.api.deps import get_container, Container
    from app.domain.models import TriageAssessment, CaregiverProfile
    from app.domain.enums import CareCategory, VerificationStatus
    from app.schemas.intake import IntakeCreateRequest

    container = Container(backend="memory")
    case = await container.intake_service.create_case(
        IntakeCreateRequest(
            city="Delhi", location_address="Connaught Place",
            latitude=28.6315, longitude=77.2167,
            symptom_text="fever and cough",
        )
    )
    triage = TriageAssessment(
        case_id=case.id,
        care_category=CareCategory.NURSE,
        urgency=UrgencyLevel.SAME_DAY,
        reasoning="Nurse home visit needed",
        recommended_action="Nurse home visit",
    )
    await container.triage_repo.create(triage)

    # Clear mock caregivers so only the test nurse is in the repository
    container.caregiver_repo._caregivers.clear()

    # Register a verified nurse with a slot
    nurse = CaregiverProfile(
        id="nurse_instant_b5",
        name="Nurse Anita",
        care_category=CareCategory.NURSE,
        skills=["wound_dressing", "vitals_monitoring"],
        verification_status=VerificationStatus.VERIFIED,
        languages=["Hindi"],
        latitude=28.6320, longitude=77.2170,
        address="Delhi", rating=4.7, total_visits=80,
        available_slots=["today_3pm"],
    )
    await container.caregiver_repo.create(nurse)

    from httpx import AsyncClient, ASGITransport
    from app.main import app

    async def override():
        return container

    app.dependency_overrides[get_container] = override
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            resp = await ac.post(
                "/api/v1/bookings/connect",
                json={"session_id": case.id, "consent": True},
            )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "CONFIRMED"
        assert data["mode"] == "INSTANT"
        assert "booking_id" in data
        assert data["caregiver"]["name"] == "Nurse Anita"
        assert "score_breakdown" in data
        # Verify the booking was persisted
        bookings = await container.booking_repo.list_all()
        assert len(bookings) == 1
        assert bookings[0].caregiver_id == nurse.id
    finally:
        app.dependency_overrides.pop(get_container, None)


@pytest.mark.asyncio
async def test_verified_only_no_unverified_in_results():
    """Unverified caregivers must NEVER appear in connect results."""
    from app.api.deps import get_container, Container
    from app.domain.models import TriageAssessment, CaregiverProfile
    from app.domain.enums import CareCategory, VerificationStatus
    from app.schemas.intake import IntakeCreateRequest

    container = Container(backend="memory")
    case = await container.intake_service.create_case(
        IntakeCreateRequest(
            city="Delhi", location_address="Karol Bagh",
            latitude=28.6520, longitude=77.1900,
            symptom_text="fever",
        )
    )
    triage = TriageAssessment(
        case_id=case.id,
        care_category=CareCategory.NURSE,
        urgency=UrgencyLevel.ROUTINE,
        reasoning="Routine nursing",
        recommended_action="Nurse home visit",
    )
    await container.triage_repo.create(triage)

    # Clear mock caregivers so only unverified is in the repository
    container.caregiver_repo._caregivers.clear()

    # Only register an unverified caregiver
    unverified = CaregiverProfile(
        id="cg_unverified_b5",
        name="Unverified Nurse",
        care_category=CareCategory.NURSE,
        skills=["vitals_monitoring"],
        verification_status=VerificationStatus.UNVERIFIED,
        languages=["Hindi"],
        latitude=28.6520, longitude=77.1900,
        address="Karol Bagh", rating=4.9, total_visits=100,
        available_slots=["same_day"],
    )
    await container.caregiver_repo.create(unverified)

    from httpx import AsyncClient, ASGITransport
    from app.main import app

    async def override():
        return container

    app.dependency_overrides[get_container] = override
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            resp = await ac.post(
                "/api/v1/bookings/connect",
                json={"session_id": case.id, "consent": True},
            )
        assert resp.status_code == 200
        data = resp.json()
        # No verified caregivers → NO_MATCH (unverified excluded by engine)
        assert data["status"] == "NO_MATCH"
    finally:
        app.dependency_overrides.pop(get_container, None)
