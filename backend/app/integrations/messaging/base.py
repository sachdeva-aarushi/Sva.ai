from abc import ABC, abstractmethod
from typing import Optional
from app.domain.models import OutboxMessage
from app.domain.enums import MessageIntent


class MessagingProvider(ABC):
    @abstractmethod
    async def send_text(self, to: str, body: str) -> str:
        """
        Sends a text message (e.g. WhatsApp, SMS).
        Returns provider message ID or delivery reference.
        """
        pass

    async def send_message(
        self,
        recipient: str,
        content: str,
        intent: MessageIntent,
        campaign_id: Optional[str] = None,
        simulate_delivery: bool = True,
    ) -> OutboxMessage:
        """Backwards compatible helper for existing campaign dispatcher."""
        ref = await self.send_text(to=recipient, body=content)
        return OutboxMessage(
            id=f"msg_{ref}",
            recipient=recipient,
            content=content,
            intent=intent,
            campaign_id=campaign_id,
        )


# Alias IMessagingProvider to MessagingProvider for backwards compatibility
IMessagingProvider = MessagingProvider
