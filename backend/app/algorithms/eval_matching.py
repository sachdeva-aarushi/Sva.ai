"""
backend/app/algorithms/eval_matching.py

Offline evaluation and weight tuning for CaregiverMatchingEngine.
Includes:
1. 40 synthetic query -> expected-best-caregiver evaluation cases across 5 audience segments.
2. NDCG@3 ranking evaluation metric implementation.
3. Grid search weight tuner per audience profile that optimizes NDCG@3 and saves to config.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional
from pydantic import BaseModel, Field
import yaml

from app.domain.models import CaregiverProfile, PatientCase, SymptomItem
from app.domain.enums import CareCategory, VerificationStatus
from app.algorithms.matching_engine import CaregiverMatchingEngine


KNOWLEDGE_DIR = Path(__file__).resolve().parent.parent / "knowledge"
AUDIENCE_CONFIG_PATH = KNOWLEDGE_DIR / "audience_profiles.yaml"


class EvalCase(BaseModel):
    """Synthetic evaluation case for offline matching benchmark."""
    case_id: str
    audience: str
    target_category: CareCategory
    patient_case: PatientCase
    candidate_pool: List[CaregiverProfile]
    ground_truth_relevance: Dict[str, float] = Field(
        description="Caregiver ID to relevance grade (3: Ideal, 2: Good, 1: Acceptable, 0: Irrelevant)"
    )


# ─────────────────────────────────────────────────────────────────────────────
# NDCG@3 METRIC COMPUTATION
# ─────────────────────────────────────────────────────────────────────────────

def compute_dcg_at_k(relevance_scores: List[float], k: int = 3) -> float:
    """Computes Discounted Cumulative Gain at rank k."""
    dcg = 0.0
    for i, rel in enumerate(relevance_scores[:k]):
        # Standard formulation: (2^rel - 1) / log2(rank + 1)
        dcg += (math.pow(2, rel) - 1.0) / math.log2(i + 2)
    return dcg


def compute_ndcg_at_k(
    ranked_ids: List[str],
    ground_truth: Dict[str, float],
    k: int = 3,
) -> float:
    """
    Computes Normalized Discounted Cumulative Gain at rank k.
    NDCG@k = DCG@k / IDCG@k
    Returns 1.0 if IDCG is 0 (i.e. no relevant items).
    """
    if not ranked_ids or not ground_truth:
        return 1.0

    # Actual DCG
    actual_relevances = [ground_truth.get(cid, 0.0) for cid in ranked_ids[:k]]
    actual_dcg = compute_dcg_at_k(actual_relevances, k=k)

    # Ideal DCG
    all_relevances = sorted(ground_truth.values(), reverse=True)
    ideal_dcg = compute_dcg_at_k(all_relevances, k=k)

    if ideal_dcg <= 0.0:
        return 1.0

    return round(actual_dcg / ideal_dcg, 4)


def evaluate_engine_ndcg(
    engine: CaregiverMatchingEngine,
    eval_cases: List[EvalCase],
    k: int = 3,
) -> Dict[str, Any]:
    """
    Evaluates CaregiverMatchingEngine on a list of EvalCases.
    Returns mean NDCG@k overall and per-audience breakdown.
    """
    scores_per_audience: Dict[str, List[float]] = {}
    all_scores: List[float] = []

    for case in eval_cases:
        ranked_candidates = engine.rank_candidates(
            caregivers=case.candidate_pool,
            target_category=case.target_category,
            patient_case=case.patient_case,
        )
        ranked_ids = [c.caregiver.id for c in ranked_candidates]
        score = compute_ndcg_at_k(ranked_ids, case.ground_truth_relevance, k=k)

        all_scores.append(score)
        scores_per_audience.setdefault(case.audience, []).append(score)

    overall_mean = round(sum(all_scores) / len(all_scores), 4) if all_scores else 0.0
    audience_means = {
        aud: round(sum(scs) / len(scs), 4)
        for aud, scs in scores_per_audience.items()
    }

    return {
        "overall_ndcg": overall_mean,
        "audience_ndcg": audience_means,
        "total_cases": len(eval_cases),
    }


# ─────────────────────────────────────────────────────────────────────────────
# 40 SYNTHETIC EVALUATION BENCHMARK DATASET
# ─────────────────────────────────────────────────────────────────────────────

def _make_cg(
    cid: str,
    name: str,
    category: CareCategory,
    lat: float,
    lon: float,
    skills: List[str],
    rating: float,
    slots: List[str],
    langs: List[str],
    rr: float = 0.95,
) -> CaregiverProfile:
    return CaregiverProfile(
        id=cid,
        name=name,
        care_category=category,
        verification_status=VerificationStatus.VERIFIED,
        latitude=lat,
        longitude=lon,
        address="Delhi Central",
        skills=skills,
        languages=langs,
        rating=rating,
        total_visits=20,
        available_slots=slots,
        response_rate=rr,
    )


def build_40_synthetic_eval_cases() -> List[EvalCase]:
    """
    Builds exactly 40 synthetic evaluation cases across 5 audience categories (8 per audience):
      1. general (8 cases)
      2. elder (8 cases)
      3. parent_child (8 cases)
      4. youth_mental_wellness (8 cases)
      5. adult_home_care (8 cases)
    """
    cases: List[EvalCase] = []

    # Reference coordinates: New Delhi central (28.6139, 77.2090)

    # ═════════════════════════════════════════════════════════════════════════
    # 1. GENERAL AUDIENCE (8 Cases)
    # ═════════════════════════════════════════════════════════════════════════
    for i in range(1, 9):
        cid = f"gen_case_{i}"
        target_cat = CareCategory.NURSE if i % 2 == 1 else CareCategory.PARAMEDIC
        patient = PatientCase(
            id=cid,
            care_category_preference=target_cat,
            latitude=28.6139,
            longitude=77.2090,
            preferred_language="en",
            scheduling_preference="morning",
            extracted_symptoms=[SymptomItem(symptom="fever", severity="moderate")],
        )
        pool = [
            _make_cg(f"{cid}_cg_ideal", "Ideal Nurse", target_cat, 28.618, 77.212, ["vitals_monitoring", "temperature_management"], 4.9, ["morning"], ["en", "hi"], 0.98),
            _make_cg(f"{cid}_cg_good", "Good Nurse", target_cat, 28.630, 77.220, ["vitals_monitoring"], 4.5, ["morning"], ["en"], 0.90),
            _make_cg(f"{cid}_cg_far", "Far Nurse", target_cat, 28.740, 77.290, ["vitals_monitoring"], 4.7, ["morning"], ["en"], 0.85),
            _make_cg(f"{cid}_cg_no_slot", "No Slot Nurse", target_cat, 28.615, 77.210, ["vitals_monitoring"], 4.8, ["evening"], ["en"], 0.95),
            _make_cg(f"{cid}_cg_unskilled", "Low Skill", target_cat, 28.619, 77.211, ["dietary_counselling"], 3.8, ["morning"], ["en"], 0.70),
        ]
        gt = {
            f"{cid}_cg_ideal": 3.0,
            f"{cid}_cg_good": 2.0,
            f"{cid}_cg_far": 1.0,
            f"{cid}_cg_no_slot": 1.0,
            f"{cid}_cg_unskilled": 0.0,
        }
        cases.append(EvalCase(
            case_id=cid,
            audience="general",
            target_category=target_cat,
            patient_case=patient,
            candidate_pool=pool,
            ground_truth_relevance=gt,
        ))

    # ═════════════════════════════════════════════════════════════════════════
    # 2. ELDER AUDIENCE (8 Cases) — Prioritises Language, Elderly Care & Rating
    # ═════════════════════════════════════════════════════════════════════════
    for i in range(1, 9):
        cid = f"elder_case_{i}"
        patient = PatientCase(
            id=cid,
            care_category_preference=CareCategory.NURSE,
            latitude=28.6139,
            longitude=77.2090,
            preferred_language="hi",
            scheduling_preference="afternoon",
            extracted_symptoms=[
                SymptomItem(symptom="elderly", severity="moderate"),
                SymptomItem(symptom="vitals_monitoring", severity="mild"),
            ],
        )
        pool = [
            _make_cg(f"{cid}_cg_ideal", "Elder Specialist", CareCategory.NURSE, 28.625, 77.215, ["elderly_care", "mobility_assistance", "vitals_monitoring"], 4.9, ["afternoon"], ["hi", "hinglish"], 0.99),
            _make_cg(f"{cid}_cg_good", "Hindi Speaker", CareCategory.NURSE, 28.620, 77.212, ["elderly_care", "vitals_monitoring"], 4.4, ["afternoon"], ["hi"], 0.92),
            _make_cg(f"{cid}_cg_no_lang", "English Only High Rating", CareCategory.NURSE, 28.615, 77.211, ["elderly_care"], 5.0, ["afternoon"], ["en"], 0.95),
            _make_cg(f"{cid}_cg_no_elder", "General Nurse", CareCategory.NURSE, 28.618, 77.214, ["wound_dressing"], 4.5, ["afternoon"], ["hi"], 0.88),
            _make_cg(f"{cid}_cg_bad_rr", "Low Response Rate", CareCategory.NURSE, 28.622, 77.216, ["elderly_care"], 4.2, ["afternoon"], ["hi"], 0.50),
        ]
        gt = {
            f"{cid}_cg_ideal": 3.0,
            f"{cid}_cg_good": 2.0,
            f"{cid}_cg_no_lang": 1.0,
            f"{cid}_cg_no_elder": 0.0,
            f"{cid}_cg_bad_rr": 0.0,
        }
        cases.append(EvalCase(
            case_id=cid,
            audience="elder",
            target_category=CareCategory.NURSE,
            patient_case=patient,
            candidate_pool=pool,
            ground_truth_relevance=gt,
        ))

    # ═════════════════════════════════════════════════════════════════════════
    # 3. PARENT-CHILD AUDIENCE (8 Cases) — Pediatric Care Skills Critical
    # ═════════════════════════════════════════════════════════════════════════
    for i in range(1, 9):
        cid = f"parent_child_case_{i}"
        patient = PatientCase(
            id=cid,
            care_category_preference=CareCategory.NURSE,
            latitude=28.6139,
            longitude=77.2090,
            preferred_language="en",
            scheduling_preference="morning",
            extracted_symptoms=[
                SymptomItem(symptom="child", severity="moderate"),
                SymptomItem(symptom="fever", severity="moderate"),
            ],
        )
        pool = [
            _make_cg(f"{cid}_cg_ideal", "Pediatric Pro", CareCategory.NURSE, 28.620, 77.214, ["pediatric_care", "child_vitals", "temperature_management"], 4.9, ["morning"], ["en", "hi"], 0.97),
            _make_cg(f"{cid}_cg_good", "Child Nurse", CareCategory.NURSE, 28.630, 77.225, ["pediatric_care"], 4.6, ["morning"], ["en"], 0.90),
            _make_cg(f"{cid}_cg_distant_ped", "Far Pediatric Pro", CareCategory.NURSE, 28.730, 77.290, ["pediatric_care", "child_vitals"], 4.7, ["morning"], ["en"], 0.85),
            _make_cg(f"{cid}_cg_adult_only", "Adult Nurse No Peds", CareCategory.NURSE, 28.615, 77.210, ["wound_dressing", "vitals_monitoring"], 4.8, ["morning"], ["en"], 0.95),
            _make_cg(f"{cid}_cg_unverified", "Poor Rating", CareCategory.NURSE, 28.618, 77.211, ["pediatric_care"], 3.5, ["morning"], ["en"], 0.60),
        ]
        gt = {
            f"{cid}_cg_ideal": 3.0,
            f"{cid}_cg_good": 2.0,
            f"{cid}_cg_distant_ped": 1.0,
            f"{cid}_cg_adult_only": 0.0,
            f"{cid}_cg_unverified": 0.0,
        }
        cases.append(EvalCase(
            case_id=cid,
            audience="parent_child",
            target_category=CareCategory.NURSE,
            patient_case=patient,
            candidate_pool=pool,
            ground_truth_relevance=gt,
        ))

    # ═════════════════════════════════════════════════════════════════════════
    # 4. YOUTH MENTAL WELLNESS (8 Cases) — Availability & Active Listening Priority
    # ═════════════════════════════════════════════════════════════════════════
    for i in range(1, 9):
        cid = f"youth_mental_case_{i}"
        patient = PatientCase(
            id=cid,
            care_category_preference=CareCategory.GP_TELECONSULT,
            latitude=28.6139,
            longitude=77.2090,
            preferred_language="hinglish",
            scheduling_preference="evening",
            extracted_symptoms=[
                SymptomItem(symptom="mental_health", severity="moderate"),
            ],
        )
        pool = [
            _make_cg(f"{cid}_cg_ideal", "Youth Counsellor", CareCategory.GP_TELECONSULT, 28.620, 77.210, ["mental_health_counselling", "active_listening", "teleconsultation"], 4.9, ["evening"], ["hinglish", "en", "hi"], 0.99),
            _make_cg(f"{cid}_cg_good", "Good Counsellor", CareCategory.GP_TELECONSULT, 28.650, 77.240, ["mental_health_counselling", "teleconsultation"], 4.6, ["evening"], ["hinglish"], 0.90),
            _make_cg(f"{cid}_cg_english_only", "English Only Strict", CareCategory.GP_TELECONSULT, 28.619, 77.212, ["mental_health_counselling"], 4.7, ["evening"], ["en"], 0.88),
            _make_cg(f"{cid}_cg_wrong_slot", "Morning Counsellor", CareCategory.GP_TELECONSULT, 28.615, 77.210, ["mental_health_counselling"], 4.8, ["morning"], ["hinglish"], 0.95),
            _make_cg(f"{cid}_cg_no_mental", "General GP", CareCategory.GP_TELECONSULT, 28.617, 77.211, ["clinical_history_taking"], 4.5, ["evening"], ["hinglish"], 0.75),
        ]
        gt = {
            f"{cid}_cg_ideal": 3.0,
            f"{cid}_cg_good": 2.0,
            f"{cid}_cg_english_only": 1.0,
            f"{cid}_cg_wrong_slot": 1.0,
            f"{cid}_cg_no_mental": 0.0,
        }
        cases.append(EvalCase(
            case_id=cid,
            audience="youth_mental_wellness",
            target_category=CareCategory.GP_TELECONSULT,
            patient_case=patient,
            candidate_pool=pool,
            ground_truth_relevance=gt,
        ))

    # ═════════════════════════════════════════════════════════════════════════
    # 5. ADULT HOME CARE (8 Cases) — Post-op, Wound Dressing & IV Infusion
    # ═════════════════════════════════════════════════════════════════════════
    for i in range(1, 9):
        cid = f"adult_home_case_{i}"
        patient = PatientCase(
            id=cid,
            care_category_preference=CareCategory.NURSE,
            latitude=28.6139,
            longitude=77.2090,
            preferred_language="en",
            scheduling_preference="morning",
            extracted_symptoms=[
                SymptomItem(symptom="post_op", severity="moderate"),
                SymptomItem(symptom="wound", severity="moderate"),
            ],
        )
        pool = [
            _make_cg(f"{cid}_cg_ideal", "Post-Op Wound Expert", CareCategory.NURSE, 28.620, 77.213, ["post_op_care", "wound_dressing", "surgical_wound"], 4.9, ["morning"], ["en", "hi"], 0.98),
            _make_cg(f"{cid}_cg_good", "Wound Nurse", CareCategory.NURSE, 28.630, 77.220, ["wound_dressing"], 4.6, ["morning"], ["en"], 0.92),
            _make_cg(f"{cid}_cg_far_expert", "Far Post-Op Nurse", CareCategory.NURSE, 28.740, 77.290, ["post_op_care", "wound_dressing"], 4.8, ["morning"], ["en"], 0.85),
            _make_cg(f"{cid}_cg_no_slot", "Evening Only Post-Op", CareCategory.NURSE, 28.618, 77.212, ["post_op_care"], 4.7, ["evening"], ["en"], 0.90),
            _make_cg(f"{cid}_cg_mismatch", "Pediatric Nurse", CareCategory.NURSE, 28.616, 77.210, ["pediatric_care"], 4.5, ["morning"], ["en"], 0.80),
        ]
        gt = {
            f"{cid}_cg_ideal": 3.0,
            f"{cid}_cg_good": 2.0,
            f"{cid}_cg_far_expert": 1.0,
            f"{cid}_cg_no_slot": 1.0,
            f"{cid}_cg_mismatch": 0.0,
        }
        cases.append(EvalCase(
            case_id=cid,
            audience="adult_home_care",
            target_category=CareCategory.NURSE,
            patient_case=patient,
            candidate_pool=pool,
            ground_truth_relevance=gt,
        ))

    assert len(cases) == 40, f"Expected 40 synthetic evaluation cases, got {len(cases)}"
    return cases


# ─────────────────────────────────────────────────────────────────────────────
# GRID SEARCH TUNER PER AUDIENCE
# ─────────────────────────────────────────────────────────────────────────────

def grid_search_tune_audience(
    audience: str,
    cases: List[EvalCase],
) -> Tuple[Dict[str, float], float]:
    """
    Performs grid search to find optimal weights maximizing NDCG@3 on the audience's eval cases.
    Explores candidate weight vectors centered around audience requirements.
    """
    aud_cases = [c for c in cases if c.audience == audience]
    if not aud_cases:
        return {}, 0.0

    # Grid search candidate weight points
    if audience == "elder":
        skill_range = [0.25, 0.30]
        lang_range = [0.15, 0.20]
        dist_range = [0.15, 0.20]
        avail_range = [0.15, 0.20]
    elif audience == "parent_child":
        skill_range = [0.35, 0.40]
        lang_range = [0.08, 0.12]
        dist_range = [0.15, 0.20]
        avail_range = [0.15, 0.20]
    elif audience == "youth_mental_wellness":
        skill_range = [0.28, 0.32]
        lang_range = [0.15, 0.20]
        dist_range = [0.10, 0.15]
        avail_range = [0.22, 0.28]
    else:
        skill_range = [0.28, 0.32]
        lang_range = [0.08, 0.12]
        dist_range = [0.18, 0.22]
        avail_range = [0.18, 0.22]

    best_ndcg = -1.0
    best_weights: Dict[str, float] = {}

    for w_s in skill_range:
        for w_d in dist_range:
            for w_a in avail_range:
                for w_l in lang_range:
                    remainder = round(1.0 - (w_s + w_d + w_a + w_l), 3)
                    if remainder <= 0.05:
                        continue
                    w_r = round(remainder * 0.6, 3)
                    w_rr = round(remainder * 0.4, 3)

                    engine = CaregiverMatchingEngine(
                        weight_skill=w_s,
                        weight_distance=w_d,
                        weight_availability=w_a,
                        weight_language=w_l,
                        weight_rating=w_r,
                        weight_response_rate=w_rr,
                    )

                    res = evaluate_engine_ndcg(engine, aud_cases, k=3)
                    ndcg = res["overall_ndcg"]

                    if ndcg > best_ndcg:
                        best_ndcg = ndcg
                        best_weights = {
                            "weight_skill": round(w_s, 2),
                            "weight_distance": round(w_d, 2),
                            "weight_availability": round(w_a, 2),
                            "weight_language": round(w_l, 2),
                            "weight_rating": round(w_r, 2),
                            "weight_response_rate": round(w_rr, 2),
                        }

    return best_weights, best_ndcg


def tune_all_audiences_and_save(
    config_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Executes offline grid search tuning across all 5 audience profiles,
    evaluates baseline vs tuned NDCG@3, and saves tuned weights to audience_profiles.yaml.
    """
    target_path = config_path or AUDIENCE_CONFIG_PATH
    cases = build_40_synthetic_eval_cases()

    audiences = ["general", "elder", "parent_child", "youth_mental_wellness", "adult_home_care"]
    tuned_results: Dict[str, Any] = {}

    existing_config: Dict[str, Any] = {}
    if target_path.is_file():
        try:
            with open(target_path, "r", encoding="utf-8") as f:
                existing_config = yaml.safe_load(f) or {}
        except Exception:
            existing_config = {}

    for aud in audiences:
        weights, ndcg = grid_search_tune_audience(aud, cases)
        tuned_results[aud] = {
            "weights": weights,
            "ndcg_at_3": ndcg,
        }
        if aud not in existing_config:
            existing_config[aud] = {}

        existing_config[aud].update(weights)

    with open(target_path, "w", encoding="utf-8") as f:
        yaml.safe_dump(existing_config, f, sort_keys=False)

    return tuned_results
