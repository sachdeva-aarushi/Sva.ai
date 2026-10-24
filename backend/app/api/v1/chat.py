import uuid
import logging
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from fastapi import APIRouter, Header, Depends

from app.api.deps import get_container, Container
from app.agents.state import ChatResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    user_id: Optional[str] = None
    language: str = "en"
    location: Dict[str, Any] = Field(default_factory=dict)
    profile: Dict[str, Any] = Field(default_factory=dict)


@router.post("", response_model=ChatResponse)
@router.post("/", response_model=ChatResponse)
async def chat_turn(
    req: ChatRequest,
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    container: Container = Depends(get_container),
):
    orchestrator = getattr(container, "orchestrator", None)
    if not orchestrator:
        from app.agents.orchestrator import Orchestrator
        orchestrator = Orchestrator(
            emergency_service=container.emergency_service,
            matching_service=container.matching_service,
            supabase_client=container.supabase_client,
        )
        container.orchestrator = orchestrator

    conv_id = req.conversation_id or str(uuid.uuid4())
    user_id = req.user_id or f"user_{uuid.uuid4().hex[:8]}"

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
