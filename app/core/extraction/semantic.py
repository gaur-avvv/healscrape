import re
from typing import Optional
from bs4 import BeautifulSoup
from app.core.extraction.base import BaseExtractor, ExtractionResult


class SemanticExtractor(BaseExtractor):
    strategy = "semantic"

    FIELD_PATTERNS = {
        "price": [
            r"\$[\d,]+\.?\d*",
            r"[\d,]+\.?\d*\s*(?:USD|EUR|GBP)",
        ],
        "name": [
            r"<h1[^>]*>([^<]+)</h1>",
        ],
        "image": [
            r'<img[^>]+src="([^"]+)"',
        ],
    }

    def extract(self, soup: BeautifulSoup, field_name: str, field_config: dict) -> Optional[ExtractionResult]:
        patterns = self.FIELD_PATTERNS.get(field_name, field_config.get("regex_patterns", []))
        if not patterns:
            return None
        text = soup.get_text(separator=" ", strip=True)
        for pattern in patterns:
            match = re.search(pattern, str(soup))
            if match:
                value = match.group(1) if match.lastindex else match.group(0)
                return ExtractionResult(field_name, self._normalize(value), self.strategy, confidence=0.60)
        return None
