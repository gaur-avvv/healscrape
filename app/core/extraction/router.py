from typing import Optional
from bs4 import BeautifulSoup
from app.core.extraction.base import ExtractionResult
from app.core.extraction.api import APIExtractor
from app.core.extraction.jsonld import JSONLDExtractor
from app.core.extraction.spa_state import SPAStateExtractor
from app.core.extraction.css import CSSExtractor
from app.core.extraction.xpath import XPathExtractor
from app.core.extraction.semantic import SemanticExtractor


STRATEGY_PRIORITY = [
    ("api", APIExtractor),
    ("jsonld", JSONLDExtractor),
    ("spa_state", SPAStateExtractor),
    ("css", CSSExtractor),
    ("xpath", XPathExtractor),
    ("semantic", SemanticExtractor),
]


class ExtractionRouter:
    def __init__(self):
        self._extractors = {name: cls() for name, cls in STRATEGY_PRIORITY}

    def extract_field(
        self,
        soup: BeautifulSoup,
        field_name: str,
        field_config: dict,
        failed_strategy: Optional[str] = None,
    ) -> Optional[ExtractionResult]:
        start_idx = 0
        if failed_strategy:
            for i, (name, _) in enumerate(STRATEGY_PRIORITY):
                if name == failed_strategy:
                    start_idx = i + 1
                    break

        for name, _ in STRATEGY_PRIORITY[start_idx:]:
            extractor = self._extractors[name]
            result = extractor.extract(soup, field_name, field_config)
            if result is not None:
                return result
        return None

    def extract_all(
        self,
        soup: BeautifulSoup,
        fields: dict[str, dict],
        failed_strategy: Optional[str] = None,
    ) -> dict[str, ExtractionResult]:
        results = {}
        for field_name, field_config in fields.items():
            result = self.extract_field(soup, field_name, field_config, failed_strategy)
            if result:
                results[field_name] = result
        return results
