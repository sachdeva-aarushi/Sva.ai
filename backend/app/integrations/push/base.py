from abc import ABC, abstractmethod
from typing import Optional, Dict, Any


class PushProvider(ABC):
    @abstractmethod
    async def send(
        self,
        token: str,
        title: str,
        body: str,
        data: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Send a push notification to device push token.
        Returns notification ID / receipt ticket.
        """
        pass
