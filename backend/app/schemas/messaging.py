from typing import Optional
from datetime import datetime
from pydantic import BaseModel

from app.domain.enums import MessageDeliveryState, MessageIntent


class OutboxMessageResponse(BaseModel):
    id: str
    campaign_id: Optional[str]
    recipient: str
    intent: MessageIntent
    channel: str
    content: str
    state: MessageDeliveryState
    attempts: int
    last_error: Optional[str]
    created_at: datetime
    updated_at: datetime
