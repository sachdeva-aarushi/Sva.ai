from abc import ABC, abstractmethod
from typing import Optional
from app.domain.models import OutboxMessage
from app.domain.enums import MessageIntent


class IMessagingProvider(ABC):
    @abstractmethod
    async def send_message(
        self,
        recipient: str,
        content: str,
        intent: MessageIntent,
        campaign_id: Optional[str] = None,
        simulate_delivery: bool = True,
    ) -> OutboxMessage:
        """
        Queues and attempts to deliver a message via the messaging provider.
        """
        pass
