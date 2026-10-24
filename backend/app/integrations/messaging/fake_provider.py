import uuid
from typing import List, Dict, Optional
from app.integrations.messaging.base import MessagingProvider


class FakeMessagingProvider(MessagingProvider):
    """
    In-memory fake messaging provider for testing.
    Records sent messages and supports simulated network/provider failure.
    """

    def __init__(self, should_fail: bool = False, fail_message: str = "Simulated messaging failure"):
        self.sent_messages: List[Dict[str, str]] = []
        self.should_fail = should_fail
        self.fail_message = fail_message

    async def send_text(self, to: str, body: str) -> str:
        if self.should_fail:
            raise RuntimeError(self.fail_message)

        ref = f"fake_msg_{uuid.uuid4().hex[:10]}"
        self.sent_messages.append({"to": to, "body": body, "ref": ref})
        return ref

    def get_last_message(self) -> Optional[Dict[str, str]]:
        return self.sent_messages[-1] if self.sent_messages else None

    def clear(self) -> None:
        self.sent_messages.clear()
