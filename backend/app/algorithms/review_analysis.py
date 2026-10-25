"""
backend/app/algorithms/review_analysis.py

Rule-based review tag extraction and response rate computation for caregiver matching.
Supports Hindi, English, and Hinglish patient reviews.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Set
from pydantic import BaseModel, Field
import yaml

from app.domain.models import CaregiverProfile


KNOWLEDGE_DIR = Path(__file__).resolve().parent.parent / "knowledge"


def load_review_tag_rules() -> List[Dict[str, Any]]:
    """Loads review tag regex rules with canonical tags and sentiment values."""
    path = KNOWLEDGE_DIR / "skill_ontology.yaml"
    if not path.is_file():
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
            return data.get("review_tag_rules", [])
    except Exception:
        return []


class ReviewAnalysisResult(BaseModel):
    """Structured result of review text extraction."""
    tags: List[str] = Field(default_factory=list, description="Canonical extracted review tags")
    sentiment: float = Field(default=0.0, ge=-1.0, le=1.0, description="Aggregate sentiment score (-1.0 to 1.0)")
    positive_tags_count: int = Field(default=0, ge=0)
    negative_tags_count: int = Field(default=0, ge=0)
    matched_phrases: List[str] = Field(default_factory=list, description="Raw matching text phrases")


class ReviewAnalyzer:
    """
    Deterministic rule-based review tag extractor and sentiment scorer.
    """
    _rules_cache: Optional[List[Dict[str, Any]]] = None

    @classmethod
    def get_rules(cls) -> List[Dict[str, Any]]:
        if cls._rules_cache is None:
            cls._rules_cache = load_review_tag_rules()
        return cls._rules_cache

    @classmethod
    def extract_tags(cls, review_text: str) -> ReviewAnalysisResult:
        """
        Extracts canonical review tags and calculates sentiment from review text.
        Works across English, Hindi, and Hinglish.
        """
        if not review_text or not review_text.strip():
            return ReviewAnalysisResult(tags=[], sentiment=0.0)

        rules = cls.get_rules()
        matched_tags: List[str] = []
        matched_phrases: List[str] = []
        sentiment_scores: List[float] = []

        clean_text = review_text.strip()

        for rule in rules:
            pat = rule.get("pattern", "")
            tag = rule.get("tag", "")
            sent = float(rule.get("sentiment", 0.0))
            if not pat or not tag:
                continue

            matches = list(re.finditer(pat, clean_text))
            if matches:
                matched_tags.append(tag)
                sentiment_scores.append(sent)
                for m in matches:
                    matched_phrases.append(m.group(0))

        # Deduplicate tags preserving order
        seen: Set[str] = set()
        deduped_tags: List[str] = []
        for t in matched_tags:
            if t not in seen:
                seen.add(t)
                deduped_tags.append(t)

        pos_count = sum(1 for s in sentiment_scores if s > 0)
        neg_count = sum(1 for s in sentiment_scores if s < 0)

        if sentiment_scores:
            avg_sentiment = round(sum(sentiment_scores) / len(sentiment_scores), 3)
            # Bound within [-1.0, 1.0]
            avg_sentiment = max(-1.0, min(1.0, avg_sentiment))
        else:
            avg_sentiment = 0.0

        return ReviewAnalysisResult(
            tags=deduped_tags,
            sentiment=avg_sentiment,
            positive_tags_count=pos_count,
            negative_tags_count=neg_count,
            matched_phrases=matched_phrases,
        )

    @classmethod
    def extract_tags_and_sentiment(cls, review_text: str) -> Tuple[List[str], float]:
        """Convenience helper returning (tags, sentiment)."""
        res = cls.extract_tags(review_text)
        return res.tags, res.sentiment


def extract_review_tags(review_text: str) -> Tuple[List[str], float]:
    """Top-level convenience function returning (tags, sentiment)."""
    return ReviewAnalyzer.extract_tags_and_sentiment(review_text)


def compute_response_rate(
    caregiver: CaregiverProfile,
    campaign_history: Optional[List[Dict[str, Any]]] = None,
) -> float:
    """
    Computes caregiver response/acceptance rate with Bayesian smoothing.

    If historical campaign invites are provided:
      response_rate = (accepted + 1.9) / (total_offers + 2.0)
      Defaults to 0.95 when no data is present.
    """
    if campaign_history:
        accepted = sum(1 for c in campaign_history if c.get("status") in ("accepted", "winner", "confirmed"))
        declined_or_expired = sum(1 for c in campaign_history if c.get("status") in ("declined", "expired", "withdrawn", "timeout"))
        total = accepted + declined_or_expired
        if total > 0:
            smoothed = (accepted + 1.9) / (total + 2.0)
            return round(max(0.0, min(1.0, smoothed)), 3)

    # Check direct attribute on caregiver
    direct_rate = getattr(caregiver, "response_rate", None)
    if direct_rate is not None:
        try:
            val = float(direct_rate)
            return round(max(0.0, min(1.0, val)), 3)
        except (ValueError, TypeError):
            pass

    return 0.95
