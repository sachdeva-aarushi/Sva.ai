from abc import ABC, abstractmethod
from typing import Optional


class TelephonyProvider(ABC):
    @abstractmethod
    async def place_call(
        self,
        to: str,
        twiml_url: str,
        status_cb: Optional[str] = None,
        machine_detection: bool = True,
    ) -> str:
        """
        Places an automated outbound voice call.
        Returns provider call SID / reference identifier.
        """
        pass
