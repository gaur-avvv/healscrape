from typing import Optional
from bs4 import BeautifulSoup
from app.core.extraction.base import BaseExtractor, ExtractionResult


class APIExtractor(BaseExtractor):
    strategy = "api"

    def extract(self, soup: BeautifulSoup, field_name: str, field_config: dict) -> Optional[ExtractionResult]:
        api_path = field_config.get("api_path")
        if not api_path:
            return None
        import re
        scripts = soup.find_all("script")
        for script in scripts:
            if script.string and api_path in script.string:
                try:
                    match = re.search(rf'"{re.escape(api_path)}"\s*:\s*(\[[^\]]+\]|\{{[^}}]+\}}|[^,;]+)', script.string)
                    if match:
                        raw = match.group(1).strip().strip('"')
                        return ExtractionResult(field_name, raw, self.strategy, confidence=0.90)
                except Exception:
                    continue
        return None
