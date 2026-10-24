import uuid
from typing import Optional
from datetime import datetime, timezone
from app.domain.models import OutboxMessage
from app.domain.enums import MessageDeliveryState, MessageIntent
from app.repositories.base import IOutboxRepository
from app.integrations.messaging.base import IMessagingProvider


class MockMessagingProvider(IMessagingProvider):
    """
    Mock messaging provider recording outbox notifications with explicit state transitions:
    QUEUED -> ATTEMPTED -> DELIVERED / FAILED.
    """

    def __init__(self, outbox_repo: IOutboxRepository, simulate_network_failure: bool = False):
        self.outbox_repo = outbox_repo
        self.simulate_network_failure = simulate_network_failure

    async def send_text(self, to: str, body: str) -> str:
        if self.simulate_network_failure:
            raise RuntimeError("Simulated WhatsApp Gateway 503 Service Unavailable")
        return f"mock_ref_{uuid.uuid4().hex[:8]}"

    async def send_message(
        self,
        recipient: str,
        content: str,
        intent: MessageIntent,
        campaign_id: Optional[str] = None,
        simulate_delivery: bool = True,
    ) -> OutboxMessage:
        msg_id = f"msg_{uuid.uuid4().hex[:10]}"
        now = datetime.now(timezone.utc)

        # 1. First record message in QUEUED state
        message = OutboxMessage(
            id=msg_id,
            campaign_id=campaign_id,
            recipient=recipient,
            intent=intent,
            channel="mock_whatsapp_provider",
            content=content,
            state=MessageDeliveryState.QUEUED,
            attempts=0,
            last_error=None,
            created_at=now,
            updated_at=now,
        )
        saved = await self.outbox_repo.create(message)

        if not simulate_delivery:
            # Leave in QUEUED state for explicit asynchronous queue processing
            return saved

        # 2. Simulate dispatch attempt
        saved.attempts += 1
        saved.state = MessageDeliveryState.ATTEMPTED
        await self.outbox_repo.update(saved)

        # 3. Handle simulated failure or success
        if self.simulate_network_failure:
            saved.state = MessageDeliveryState.FAILED
            saved.last_error = "Simulated WhatsApp Gateway 503 Service Unavailable"
        else:
            saved.state = MessageDeliveryState.DELIVERED
            saved.last_error = None

        return await self.outbox_repo.update(saved)
