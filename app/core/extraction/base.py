from abc import ABC, abstractmethod
from typing import Optional, Any
from bs4 import BeautifulSoup
import re


class ExtractionResult:
    def __init__(self, field_name: str, value: Any, strategy: str, confidence: float = 1.0):
        self.field_name = field_name
        self.value = value
        self.strategy = strategy
        self.confidence = confidence


class BaseExtractor(ABC):
    @abstractmethod
    def extract(self, soup: BeautifulSoup, field_name: str, field_config: dict) -> Optional[ExtractionResult]:
        ...

    def _normalize(self, text: str) -> str:
        return re.sub(r"\s+", " ", text).strip()
