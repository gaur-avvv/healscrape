from typing import Optional
from bs4 import BeautifulSoup
from app.core.extraction.base import BaseExtractor, ExtractionResult


class CSSExtractor(BaseExtractor):
    strategy = "css"

    def extract(self, soup: BeautifulSoup, field_name: str, field_config: dict) -> Optional[ExtractionResult]:
        selector = field_config.get("css_selector")
        if not selector:
            return None
        elements = soup.select(selector)
        if not elements:
            return None
        values = [self._normalize(el.get_text()) for el in elements if el.get_text()]
        if not values:
            return None
        return ExtractionResult(field_name, values[0] if len(values) == 1 else values, self.strategy, confidence=0.85)
