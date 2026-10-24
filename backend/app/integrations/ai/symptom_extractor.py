from abc import ABC, abstractmethod
from typing import List
from app.domain.models import SymptomItem


class ISymptomExtractor(ABC):
    @abstractmethod
    async def extract_symptoms(self, text: str, language: str = "Hindi") -> List[SymptomItem]:
        """
        Extracts structured symptom items from free-text or transcribed voice input.
        """
        pass
