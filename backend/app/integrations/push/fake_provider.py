import uuid
from typing import List, Dict, Any, Optional
from app.integrations.push.base import PushProvider


class FakePushProvider(PushProvider):
    """
    Fake push provider for testing.
    """

    def __init__(self, should_fail: bool = False, fail_message: str = "Simulated push failure"):
        self.sent_pushes: List[Dict[str, Any]] = []
        self.should_fail = should_fail
        self.fail_message = fail_message

    async def send(
        self,
        token: str,
        title: str,
        body: str,
        data: Optional[Dict[str, Any]] = None,
    ) -> str:
        if self.should_fail:
            raise RuntimeError(self.fail_message)

        ref = f"fake_push_{uuid.uuid4().hex[:10]}"
        self.sent_pushes.append({
            "token": token,
            "title": title,
            "body": body,
            "data": data or {},
            "ref": ref,
        })
        return ref

    def clear(self) -> None:
        self.sent_pushes.clear()
