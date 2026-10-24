from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    PROJECT_NAME: str = "sva.ai Care Navigation Engine"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # Matching weights (from sva.ai Product Design Document page 6:
    # score = 0.35*skill_match + 0.25*distance_score + 0.20*availability + 0.10*language_match + 0.10*rating)
    WEIGHT_SKILL: float = 0.35
    WEIGHT_DISTANCE: float = 0.25
    WEIGHT_AVAILABILITY: float = 0.20
    WEIGHT_LANGUAGE: float = 0.10
    WEIGHT_RATING: float = 0.10

    # Geographic limits
    MAX_SERVICE_RADIUS_KM: float = 30.0  # Max default serviceable radius in km

    # Campaign configuration
    CAMPAIGN_DEFAULT_BATCH_SIZE: int = 5
    REQUEST_EXPIRATION_SECONDS: int = 300  # 5 minutes default response window

    # Safety & Triage
    EMERGENCY_PHONE_NUMBER: str = "108"

    # Twilio WhatsApp Configuration
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_WHATSAPP_FROM: str = "whatsapp:+14155238886"
    CAREGIVER_WHATSAPP_TO: str = "whatsapp:+917372508034"
    TINYFISH_API_KEY: str = ""

    # Feature flags
    ALLOW_DEV_RESPONSE_SIMULATION: bool = True


settings = Settings()
