"""
POST /api/v1/chat  — Multi-turn chat endpoint.

Accepts a message + optional session metadata, runs the deterministic FSM
Orchestrator, and returns a ChatResponse including the triage recommendation,
emergency payload (if triggered), and caregiver matches (if booking requested).

Headers:
  Idempotency-Key  — optional; if provided the same response is returned for
                     duplicate requests (safe retry on mobile reconnect).

The conversation_id is echoed in the response so any device can resume the
session by sending the same conversation_id on the next request.
"""
from __future__ import annotations

import uuid
import logging
from typing import Optional, Dict, Any

from fastapi import APIRouter, Header, Depends
from pydantic import BaseModel, Field

from app.api.deps import get_container, Container
from app.agents.state import ChatResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["Chat"])


# ──────────────────────────── Request Schema ──────────────────────────────────

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    conversation_id: Optional[str] = Field(
        default=None,
        description="Resume an existing conversation (any device). New UUID is created if omitted.",
    )
    user_id: Optional[str] = Field(
        default=None,
        description="Authenticated user ID. Anonymous ephemeral ID is generated if omitted.",
    )
    language: str = Field(
        default="en",
        description="'en' | 'hi' | 'hinglish'",
    )
    location: Dict[str, Any] = Field(
        default_factory=dict,
        description="{'lat': float, 'lng': float, 'city': str} for caregiver proximity matching.",
    )
    profile: Dict[str, Any] = Field(
        default_factory=dict,
        description="{'audience': str, 'age': int} for intake question personalisation.",
    )


# ──────────────────────────── Endpoint ───────────────────────────────────────

@router.post("", response_model=ChatResponse, summary="Send a chat message")
@router.post("/", response_model=ChatResponse, include_in_schema=False)
async def chat_turn(
    req: ChatRequest,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    container: Container = Depends(get_container),
) -> ChatResponse:
    """
    Process one conversational turn through the Orchestrator FSM.

    The orchestrator is lazily created and cached on the Container so that
    in-memory conversation state is preserved across requests within the same
    process lifetime (Supabase persistence handles cross-process / cross-device
    resumption).
    """
    # Lazily initialise the Orchestrator and attach it to the container
    orchestrator = getattr(container, "orchestrator", None)
    if orchestrator is None:
        from app.agents.orchestrator import Orchestrator
        orchestrator = Orchestrator(
            emergency_service=container.emergency_service,
            matching_service=container.matching_service,
            supabase_client=container.supabase_client,
        )
        container.orchestrator = orchestrator

    conv_id = req.conversation_id or str(uuid.uuid4())
    user_id = req.user_id or f"anon_{uuid.uuid4().hex[:8]}"

    logger.info(
        "chat_turn conv=%s user=%s lang=%s idem=%s",
        conv_id, user_id[:12], req.language, bool(idempotency_key),
    )

    response = await orchestrator.handle_turn(
        user_input=req.message,
        conversation_id=conv_id,
        user_id=user_id,
        language=req.language,
        location=req.location,
        profile=req.profile,
        idempotency_key=idempotency_key,
    )
    return response
