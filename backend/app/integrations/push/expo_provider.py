import logging
import httpx
from typing import Optional, Dict, Any
from app.integrations.push.base import PushProvider

logger = logging.getLogger(__name__)


class ExpoPush(PushProvider):
    """
    Expo Push Notification service client.
    Sends push notifications to Expo push tokens via Expo's push API.
    """

    def __init__(self, endpoint: str = "https://exp.host/--/api/v2/push/send", timeout: float = 8.0):
        self.endpoint = endpoint
        self.timeout = timeout

    async def send(
        self,
        token: str,
        title: str,
        body: str,
        data: Optional[Dict[str, Any]] = None,
    ) -> str:
        payload: Dict[str, Any] = {
            "to": token,
            "title": title,
            "body": body,
            "sound": "default",
            "priority": "high",
        }
        if data:
            payload["data"] = data

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                self.endpoint,
                json=payload,
                headers={"Accept": "application/json", "Content-Type": "application/json"},
            )
            resp.raise_for_status()
            res_json = resp.json()
            # Expo returns {"data": [{"status": "ok", "id": "..."}]}
            data_field = res_json.get("data")
            if isinstance(data_field, list) and len(data_field) > 0:
                ticket = data_field[0]
                if ticket.get("status") == "error":
                    raise RuntimeError(f"Expo push error: {ticket.get('message')}")
                return ticket.get("id", "expo_ok")
            elif isinstance(data_field, dict):
                return data_field.get("id", "expo_ok")
            return "expo_ok"
