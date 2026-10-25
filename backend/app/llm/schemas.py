"""
backend/app/llm/schemas.py

Pydantic schemas and JSON-schema generators for LLM structured outputs.
Adheres to AGENTS.md invariant: Every LLM call outputs strict JSON matching schemas.
"""
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class IntentTypeEnum(str, Enum):
    HEALTH_NEED = "HEALTH_NEED"
    EMERGENCY = "EMERGENCY"
    MENTAL_HEALTH = "MENTAL_HEALTH"
    BOOK_CAREGIVER = "BOOK_CAREGIVER"
    STATUS_CHECK = "STATUS_CHECK"
    GREETING = "GREETING"
    APP_HELP = "APP_HELP"
    OFF_TOPIC = "OFF_TOPIC"
    INJECTION = "INJECTION"
    UNCLEAR = "UNCLEAR"


class LLMIntentOutput(BaseModel):
    """Structured output expected from LLM intent analysis."""
    intent: IntentTypeEnum = Field(
        ...,
        description="The primary classified intent of the user message."
    )
    help_type: str = Field(
        default="self",
        description="'self' if reporting for oneself, 'other' if reporting for someone else."
    )
    for_whom: Optional[str] = Field(
        default=None,
        description="Relationship or person named if help_type is other (e.g., 'father', 'mother', 'child', 'dadi')."
    )
    wants_booking: bool = Field(
        default=False,
        description="True ONLY if user explicitly asked to book/connect with a nurse, doctor, or caregiver."
    )
    in_scope: bool = Field(
        default=True,
        description="False if off-topic, jailbreak, prompt injection, code generation, joke, politics, etc."
    )
    confidence: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Model confidence score between 0.0 and 1.0."
    )
    reasoning: Optional[str] = Field(
        default=None,
        description="Brief deterministic or internal rationale, not shown to the patient."
    )
