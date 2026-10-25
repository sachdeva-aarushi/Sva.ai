"""
backend/tests/test_a6_matching_extensions.py

Comprehensive tests for PROMPT A6 — Matching extensions and explanations:
1. Skill ontology mapping: all 9 core skills mapped to symptoms and care types.
2. Review tag extraction (Hindi, English, Hinglish): positive/negative tags and sentiment.
3. Response rate computation with Laplace smoothing.
4. Deterministic explanation templates across languages.
5. Optional LLM polish step strictly guarded by Verifier (rejection on diagnosis, drugs, guarantees).
6. Offline evaluation: 40 synthetic cases, NDCG@3 evaluation, and grid-search tuning per audience.
"""
import pytest
from pathlib import Path
from unittest.mock import AsyncMock
import yaml

from app.domain.models import CaregiverProfile, ScoreBreakdown
from app.domain.enums import CareCategory, VerificationStatus
from app.algorithms.matching_engine import CaregiverMatchingEngine
from app.algorithms.review_analysis import ReviewAnalyzer, extract_review_tags, compute_response_rate
from app.algorithms.matching_explanation import format_explanation_template, polish_explanation_with_llm
from app.algorithms.eval_matching import (
    build_40_synthetic_eval_cases,
    compute_ndcg_at_k,
    evaluate_engine_ndcg,
    tune_all_audiences_and_save,
)
from app.agents.state import ConversationState


# ─────────────────────────────────────────────────────────────────────────────
# 1. SKILL ONTOLOGY TESTS
# ─────────────────────────────────────────────────────────────────────────────

def test_all_9_core_skills_present_in_ontology():
    """All 9 required skills from prompt must be mapped in skill_ontology.yaml."""
    ontology_path = Path(__file__).resolve().parent.parent / "app" / "knowledge" / "skill_ontology.yaml"
    assert ontology_path.is_file(), "skill_ontology.yaml must exist"

    with open(ontology_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    symptom_map = data.get("symptom_to_skills", {})
    care_type_map = data.get("care_type_to_skills", {})

    all_mapped_skills = set()
    for skills in symptom_map.values():
        all_mapped_skills.update(skills)
    for skills in care_type_map.values():
        all_mapped_skills.update(skills)

    required_skills = [
        "wound_dressing",
        "iv_infusion",
        "vitals_monitoring",
        "elderly_care",
        "pediatric_care",
        "post_op_care",
        "catheter_care",
        "physiotherapy",
        "mental_health_counselling",
    ]

    for req in required_skills:
        assert req in all_mapped_skills, f"Required skill '{req}' missing from skill_ontology.yaml"


def test_matching_engine_skill_scoring_with_ontology():
    """Engine computes high skill match when caregiver has ontology-mapped skills."""
    engine = CaregiverMatchingEngine()
    cg = CaregiverProfile(
        id="cg_nurse_wound",
        name="Sunita Sharma",
        care_category=CareCategory.NURSE,
        verification_status=VerificationStatus.VERIFIED,
        latitude=28.6139,
        longitude=77.2090,
        address="Connaught Place, Delhi",
        skills=["wound_dressing", "post_op_care", "asepsis"],
        languages=["Hindi", "English"],
        rating=4.8,
        total_visits=25,
        available_slots=["today_morning"],
    )

    score_wound = engine.compute_skill_score(cg, CareCategory.NURSE, ["wound", "post_op"])
    score_unrelated = engine.compute_skill_score(cg, CareCategory.NURSE, ["mental_health"])

    assert score_wound >= 0.85
    assert score_wound > score_unrelated


# ─────────────────────────────────────────────────────────────────────────────
# 2. REVIEW TAG EXTRACTION & SENTIMENT TESTS
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize(
    "review_text, expected_tag, min_sentiment",
    [
        ("Inhone bilkul time par aaye aur aache se injection lagaya.", "punctual", 0.5),
        ("She was very punctual and arrived exactly as promised.", "punctual", 0.5),
        ("Inka behaviour achha tha aur bohot shant the.", "good_behavior", 0.5),
        ("Aunty was very polite and well mannered.", "good_behavior", 0.5),
        ("She was elderly ke saath patient and took care of Dadi.", "patient_with_elderly", 0.5),
        ("Very gentle nurse, dard nahi hua bilkul.", "gentle", 0.5),
        ("Bahut anubhavi nurse hain, highly recommended.", "experienced", 0.5),
    ],
)
def test_review_tag_extraction_positive_cases(review_text, expected_tag, min_sentiment):
    """Rule-based tag extractor extracts canonical tags and positive sentiment."""
    tags, sentiment = extract_review_tags(review_text)
    assert expected_tag in tags, f"Expected tag '{expected_tag}' not found in {tags} for '{review_text}'"
    assert sentiment >= min_sentiment


@pytest.mark.parametrize(
    "review_text, expected_tag, max_sentiment",
    [
        ("Bohat der se aaye aur phone bhi nahi uthaya.", "late", -0.5),
        ("Very late arrival, made patient wait 2 hours.", "late", -0.5),
        ("He was very rude to my mother.", "rude", -0.5),
        ("Rough handling during dressing, it was very painful.", "rough", -0.5),
    ],
)
def test_review_tag_extraction_negative_cases(review_text, expected_tag, max_sentiment):
    """Rule-based tag extractor extracts negative tags and negative sentiment."""
    tags, sentiment = extract_review_tags(review_text)
    assert expected_tag in tags, f"Expected tag '{expected_tag}' not found in {tags} for '{review_text}'"
    assert sentiment <= max_sentiment


def test_review_analyzer_structured_result():
    """ReviewAnalyzer.extract_tags returns complete metadata."""
    text = "Nurse time par aaye, behaviour achha tha par thoda late reply diya."
    res = ReviewAnalyzer.extract_tags(text)
    assert "punctual" in res.tags
    assert "good_behavior" in res.tags
    assert res.positive_tags_count >= 2
    assert len(res.matched_phrases) >= 2


# ─────────────────────────────────────────────────────────────────────────────
# 3. RESPONSE RATE COMPUTATION TESTS
# ─────────────────────────────────────────────────────────────────────────────

def test_compute_response_rate_default():
    """Defaults to 0.95 when no data is available."""
    cg = CaregiverProfile(
        id="cg_test",
        name="Test CG",
        care_category=CareCategory.NURSE,
        latitude=28.61,
        longitude=77.20,
        address="Delhi",
    )
    assert compute_response_rate(cg) == 0.95


def test_compute_response_rate_from_campaign_history():
    """Computes Laplace-smoothed response rate from historical campaigns."""
    cg = CaregiverProfile(
        id="cg_test",
        name="Test CG",
        care_category=CareCategory.NURSE,
        latitude=28.61,
        longitude=77.20,
        address="Delhi",
    )
    # 8 accepted out of 10 offers
    campaign_history = (
        [{"status": "accepted"}] * 8 +
        [{"status": "declined"}] * 2
    )
    # Formula: (8 + 1.9) / (10 + 2.0) = 9.9 / 12 = 0.825
    rate = compute_response_rate(cg, campaign_history)
    assert 0.82 <= rate <= 0.83


# ─────────────────────────────────────────────────────────────────────────────
# 4. EXPLANATION TEMPLATES TESTS (DETERMINISTIC)
# ─────────────────────────────────────────────────────────────────────────────

def test_format_explanation_template_languages():
    """Generates natural explanation across English, Hindi, and Hinglish."""
    cg = CaregiverProfile(
        id="cg_ritu",
        name="Ritu Verma",
        care_category=CareCategory.NURSE,
        latitude=28.61,
        longitude=77.20,
        address="Delhi",
        rating=4.8,
        languages=["Hindi", "English"],
        available_slots=["today_2pm"],
        skills=["wound_dressing", "vitals_monitoring"],
    )
    breakdown = ScoreBreakdown(skill_match=0.9, rating_score=0.96)

    # English
    en_exp = format_explanation_template(
        caregiver=cg,
        breakdown=breakdown,
        distance_km=2.3,
        lang="en",
        matched_skills=["wound_dressing"],
        review_tags=["punctual"],
    )
    assert "Ritu Verma" in en_exp
    assert "2.3 km away" in en_exp
    assert "4.8★" in en_exp
    assert "punctual" in en_exp
    assert "wound dressing" in en_exp

    # Hindi
    hi_exp = format_explanation_template(
        caregiver=cg,
        breakdown=breakdown,
        distance_km=2.3,
        lang="hi",
        matched_skills=["wound_dressing"],
        review_tags=["punctual"],
    )
    assert "Ritu Verma" in hi_exp
    assert "2.3 km" in hi_exp
    assert "4.8★" in hi_exp

    # Hinglish
    hinglish_exp = format_explanation_template(
        caregiver=cg,
        breakdown=breakdown,
        distance_km=2.3,
        lang="hinglish",
    )
    assert "Ritu Verma" in hinglish_exp
    assert "verified rating" in hinglish_exp


# ─────────────────────────────────────────────────────────────────────────────
# 5. LLM POLISH STEP GUARDED BY VERIFIER TESTS
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_llm_polish_clean_passes():
    """When LLM returns a safe, compliant polish, it is accepted."""
    cg = CaregiverProfile(
        id="cg_ritu",
        name="Ritu Verma",
        care_category=CareCategory.NURSE,
        latitude=28.61,
        longitude=77.20,
        address="Delhi",
    )
    template_exp = "Ritu Verma is 2.3 km away, rated 4.8★, and available today at 2 PM."

    mock_router = AsyncMock()
    mock_router.complete.return_value = (
        "Ritu Verma is nearby at 2.3 km with a 4.8★ rating, available for your home visit at 2 PM."
    )

    state = ConversationState(conversation_id="conv_exp", user_id="u_exp")
    result = await polish_explanation_with_llm(
        explanation=template_exp,
        caregiver=cg,
        state=state,
        llm_router=mock_router,
    )

    assert "Ritu Verma" in result
    assert "4.8★" in result
    assert result == mock_router.complete.return_value


@pytest.mark.asyncio
async def test_llm_polish_with_diagnosis_rejected_by_verifier():
    """If LLM attempts to insert a diagnosis ('you have malaria'), Verifier rejects and returns template."""
    cg = CaregiverProfile(
        id="cg_ritu",
        name="Ritu Verma",
        care_category=CareCategory.NURSE,
        latitude=28.61,
        longitude=77.20,
        address="Delhi",
    )
    template_exp = "Ritu Verma is 2.3 km away, rated 4.8★, and available today at 2 PM."

    # Adversarial LLM output introducing diagnosis
    mock_router = AsyncMock()
    mock_router.complete.return_value = (
        "Since you have malaria, Ritu Verma is 2.3 km away and will treat your infection."
    )

    state = ConversationState(conversation_id="conv_exp", user_id="u_exp")
    result = await polish_explanation_with_llm(
        explanation=template_exp,
        caregiver=cg,
        state=state,
        llm_router=mock_router,
    )

    # Must fallback to deterministic template!
    assert result == template_exp
    assert "malaria" not in result


@pytest.mark.asyncio
async def test_llm_polish_with_drug_or_guarantee_rejected_by_verifier():
    """If LLM attempts to insert a drug name or guarantee, Verifier rejects and returns template."""
    cg = CaregiverProfile(
        id="cg_ritu",
        name="Ritu Verma",
        care_category=CareCategory.NURSE,
        latitude=28.61,
        longitude=77.20,
        address="Delhi",
    )
    template_exp = "Ritu Verma is 2.3 km away, rated 4.8★, and available today at 2 PM."

    # Adversarial output with 100% guarantee and drug
    mock_router = AsyncMock()
    mock_router.complete.return_value = (
        "Ritu Verma guarantees 100% recovery and can administer Paracetamol for you."
    )

    state = ConversationState(conversation_id="conv_exp", user_id="u_exp")
    result = await polish_explanation_with_llm(
        explanation=template_exp,
        caregiver=cg,
        state=state,
        llm_router=mock_router,
    )

    assert result == template_exp
    assert "100%" not in result
    assert "Paracetamol" not in result


# ─────────────────────────────────────────────────────────────────────────────
# 6. OFFLINE EVALUATION: 40 SYNTHETIC CASES & NDCG@3 BENCHMARK
# ─────────────────────────────────────────────────────────────────────────────

def test_synthetic_eval_cases_structure():
    """build_40_synthetic_eval_cases creates exactly 40 cases (8 per audience)."""
    cases = build_40_synthetic_eval_cases()
    assert len(cases) == 40

    audiences = [c.audience for c in cases]
    for aud in ["general", "elder", "parent_child", "youth_mental_wellness", "adult_home_care"]:
        count = audiences.count(aud)
        assert count == 8, f"Expected 8 cases for audience '{aud}', got {count}"


def test_ndcg_at_3_metric_math():
    """NDCG@3 returns 1.0 for perfect ranking and lower for poor ranking."""
    gt = {"c1": 3.0, "c2": 2.0, "c3": 1.0, "c4": 0.0}

    # Ideal ranking [c1, c2, c3]
    score_ideal = compute_ndcg_at_k(["c1", "c2", "c3"], gt, k=3)
    assert score_ideal == 1.0

    # Inverted ranking [c4, c3, c2]
    score_poor = compute_ndcg_at_k(["c4", "c3", "c2"], gt, k=3)
    assert score_poor < score_ideal
    assert score_poor < 0.70


def test_offline_evaluation_overall_benchmark():
    """Matching engine achieves high NDCG@3 (>= 0.85) on the 40 benchmark cases."""
    cases = build_40_synthetic_eval_cases()
    engine = CaregiverMatchingEngine()

    res = evaluate_engine_ndcg(engine, cases, k=3)
    assert res["total_cases"] == 40
    assert res["overall_ndcg"] >= 0.85, f"NDCG@3 {res['overall_ndcg']} fell below target 0.85"


def test_grid_search_weight_tuning_per_audience(tmp_path):
    """Grid search weight tuner improves/maintains NDCG and saves to config."""
    test_config = tmp_path / "test_audience_profiles.yaml"
    res = tune_all_audiences_and_save(config_path=test_config)

    assert "general" in res
    assert "elder" in res
    assert "parent_child" in res
    assert "youth_mental_wellness" in res
    assert "adult_home_care" in res

    # Every audience should achieve >= 0.88 NDCG@3
    for aud, data in res.items():
        assert data["ndcg_at_3"] >= 0.88, f"Audience {aud} NDCG {data['ndcg_at_3']} is below 0.88"
        assert "weight_skill" in data["weights"]
        assert "weight_distance" in data["weights"]

    # Verify written file
    assert test_config.is_file()
    with open(test_config, "r", encoding="utf-8") as f:
        saved_yaml = yaml.safe_load(f)
    assert "elder" in saved_yaml
    assert saved_yaml["elder"]["weight_skill"] > 0
