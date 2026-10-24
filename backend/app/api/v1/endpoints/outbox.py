from fastapi import APIRouter, Depends
from typing import List

from app.schemas.messaging import OutboxMessageResponse
from app.api.deps import get_outbox_repo

router = APIRouter(prefix="/outbox", tags=["Messaging Outbox & Notification Tracking"])


@router.get("", response_model=List[OutboxMessageResponse])
async def list_outbox_messages(
    limit: int = 50,
    outbox_repo=Depends(get_outbox_repo),
):
    """
    List messages in the notification outbox.
    Provides tracking of delivery state (QUEUED, ATTEMPTED, DELIVERED, FAILED),
    attempt count, and provider errors.
    """
    messages = await outbox_repo.list_all(limit=limit)
    return [
        OutboxMessageResponse(
            id=m.id,
            campaign_id=m.campaign_id,
            recipient=m.recipient,
            intent=m.intent,
            channel=m.channel,
            content=m.content,
            state=m.state,
            attempts=m.attempts,
            last_error=m.last_error,
            created_at=m.created_at,
            updated_at=m.updated_at,
        )
        for m in messages
    ]
