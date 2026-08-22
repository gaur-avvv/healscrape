from typing import Optional
from bs4 import BeautifulSoup
from app.core.extraction.base import BaseExtractor, ExtractionResult


class JSONLDExtractor(BaseExtractor):
    strategy = "jsonld"

    def extract(self, soup: BeautifulSoup, field_name: str, field_config: dict) -> Optional[ExtractionResult]:
        import json
        scripts = soup.find_all("script", type="application/ld+json")
        for script in scripts:
            try:
                data = json.loads(script.string)
                if isinstance(data, dict):
                    value = data.get(field_name)
                    if value is not None:
                        return ExtractionResult(field_name, value, self.strategy, confidence=0.95)
                if isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict):
                            value = item.get(field_name)
                            if value is not None:
                                return ExtractionResult(field_name, value, self.strategy, confidence=0.95)
            except (json.JSONDecodeError, TypeError):
                continue
        return None
