import os
import logging
import asyncio
import httpx
from typing import Optional

from app.integrations.messaging.base import MessagingProvider

logger = logging.getLogger("sva.ai.messaging.greenapi")


class GreenApiMessaging(MessagingProvider):
    def __init__(
        self,
        instance_id: Optional[str] = None,
        token: Optional[str] = None,
        override_phone: Optional[str] = None,
        max_retries: int = 2,
    ):
        self.instance_id = instance_id or os.getenv("GREEN_API_INSTANCE", "")
        self.token = token or os.getenv("GREEN_API_TOKEN", "")
        self.override_phone = override_phone or os.getenv("OVERRIDE_CAREGIVER_PHONE", "")
        self.max_retries = max_retries

    def _format_chat_id(self, phone: str) -> str:
        clean = str(phone).replace("whatsapp:", "").replace("+", "").replace("-", "").replace(" ", "").strip()
        return f"{clean}@c.us"

    async def send_text(self, to: str, body: str) -> str:
        target_phone = self.override_phone if self.override_phone else to
        chat_id = self._format_chat_id(target_phone)

        if not self.instance_id or not self.token:
            logger.warning("Green API instance/token not configured; message queued without live send.")
            return f"green_mock_{chat_id[:10]}"

        url = f"https://api.green-api.com/waInstance{self.instance_id}/sendMessage/{self.token}"
        payload = {"chatId": chat_id, "message": body}

        last_error = None
        for attempt in range(self.max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.post(url, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    message_id = data.get("idMessage", f"id_{chat_id[:8]}")
                    logger.info(f"Green API message successfully sent to {chat_id} (msg_id={message_id})")
                    return message_id
            except Exception as e:
                last_error = e
                logger.warning(f"Green API send attempt {attempt + 1} failed for {chat_id}: {e}")
                if attempt < self.max_retries:
                    await asyncio.sleep(0.5 * (2 ** attempt))

        raise RuntimeError(f"Green API send_text failed after {self.max_retries + 1} attempts: {last_error}")
