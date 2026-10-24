import os
import logging
import httpx
from typing import Optional

from app.integrations.telephony.base import TelephonyProvider

logger = logging.getLogger("sva.ai.telephony.twilio")


class TwilioTelephony(TelephonyProvider):
    def __init__(
        self,
        account_sid: Optional[str] = None,
        auth_token: Optional[str] = None,
        from_phone: Optional[str] = None,
    ):
        self.account_sid = account_sid or os.getenv("TWILIO_ACCOUNT_SID", "")
        self.auth_token = auth_token or os.getenv("TWILIO_AUTH_TOKEN", "")
        self.from_phone = from_phone or os.getenv("TWILIO_VOICE_FROM", "")
        self.base_url = f"https://api.twilio.com/2010-04-01/Accounts/{self.account_sid}/Calls.json"

    async def place_call(
        self,
        to: str,
        twiml_url: str,
        status_cb: Optional[str] = None,
        machine_detection: bool = True,
    ) -> str:
        if not self.account_sid or not self.auth_token or not self.from_phone:
            logger.warning("Twilio credentials not fully set; cannot place real outbound call.")
            raise RuntimeError("Twilio account_sid, auth_token, and from_phone must be configured")

        payload = {
            "To": to,
            "From": self.from_phone,
            "Url": twiml_url,
        }
        if status_cb:
            payload["StatusCallback"] = status_cb
            payload["StatusCallbackEvent"] = ["initiated", "ringing", "answered", "completed"]
            payload["StatusCallbackMethod"] = "POST"
        if machine_detection:
            payload["MachineDetection"] = "Enable"

        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                self.base_url,
                data=payload,
                auth=(self.account_sid, self.auth_token),
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("sid", "")
