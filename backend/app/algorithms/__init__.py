from app.algorithms.distance import haversine_distance_km
from app.algorithms.matching_engine import CaregiverMatchingEngine
from app.algorithms.review_analysis import ReviewAnalyzer, extract_review_tags, compute_response_rate
from app.algorithms.matching_explanation import format_explanation_template, polish_explanation_with_llm
from app.algorithms.eval_matching import (
    EvalCase,
    build_40_synthetic_eval_cases,
    compute_ndcg_at_k,
    evaluate_engine_ndcg,
    grid_search_tune_audience,
    tune_all_audiences_and_save,
)

__all__ = [
    "haversine_distance_km",
    "CaregiverMatchingEngine",
    "ReviewAnalyzer",
    "extract_review_tags",
    "compute_response_rate",
    "format_explanation_template",
    "polish_explanation_with_llm",
    "EvalCase",
    "build_40_synthetic_eval_cases",
    "compute_ndcg_at_k",
    "evaluate_engine_ndcg",
    "grid_search_tune_audience",
    "tune_all_audiences_and_save",
]
