import uuid
from typing import Optional, List, Dict, Any

from app.integrations.telephony.base import TelephonyProvider


class FakeTelephonyProvider(TelephonyProvider):
    def __init__(self, should_fail: bool = False):
        self.should_fail = should_fail
        self.calls: List[Dict[str, Any]] = []

    @property
    def placed_calls(self) -> List[Dict[str, Any]]:
        return self.calls

    async def place_call(
        self,
        to: str,
        twiml_url: str,
        status_cb: Optional[str] = None,
        machine_detection: bool = True,
    ) -> str:
        if self.should_fail:
            raise RuntimeError("FakeTelephonyProvider simulated telephony failure")

        call_sid = f"CA_{uuid.uuid4().hex[:16]}"
        self.calls.append({
            "sid": call_sid,
            "to": to,
            "twiml_url": twiml_url,
            "status_cb": status_cb,
            "machine_detection": machine_detection,
            "status": "queued",
        })
        return call_sid
