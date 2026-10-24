import os
import logging
import httpx
from typing import Optional
from app.integrations.messaging.base import MessagingProvider

logger = logging.getLogger(__name__)


class TwilioWhatsAppMessaging(MessagingProvider):
    """
    Twilio WhatsApp Messaging implementation using httpx.
    """

    def __init__(
        self,
        account_sid: Optional[str] = None,
        auth_token: Optional[str] = None,
        from_number: Optional[str] = None,
        timeout: float = 8.0,
    ):
        self.account_sid = account_sid or os.environ.get("TWILIO_ACCOUNT_SID", "")
        self.auth_token = auth_token or os.environ.get("TWILIO_AUTH_TOKEN", "")
        self.from_number = from_number or os.environ.get("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
        self.timeout = timeout

        if not self.account_sid or not self.auth_token:
            logger.warning("TwilioWhatsAppMessaging initialized without complete credentials.")

    async def send_text(self, to: str, body: str) -> str:
        if not self.account_sid or not self.auth_token:
            raise ValueError("Twilio credentials not configured")

        # Twilio WhatsApp requires numbers with whatsapp: prefix
        clean_to = to.strip()
        if not clean_to.startswith("whatsapp:"):
            clean_to = f"whatsapp:{clean_to}"

        url = f"https://api.twilio.com/2010-04-01/Accounts/{self.account_sid}/Messages.json"
        data = {
            "From": self.from_number,
            "To": clean_to,
            "Body": body,
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                url,
                data=data,
                auth=(self.account_sid, self.auth_token),
            )
            resp.raise_for_status()
            res_data = resp.json()
            return res_data.get("sid", "twilio_ok")
