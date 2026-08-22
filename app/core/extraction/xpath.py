from typing import Optional
from bs4 import BeautifulSoup
from app.core.extraction.base import BaseExtractor, ExtractionResult


class XPathExtractor(BaseExtractor):
    strategy = "xpath"

    def extract(self, soup: BeautifulSoup, field_name: str, field_config: dict) -> Optional[ExtractionResult]:
        from lxml import etree
        xpath = field_config.get("xpath")
        if not xpath:
            return None
        try:
            tree = etree.HTML(str(soup))
            elements = tree.xpath(xpath)
            if not elements:
                return None
            values = [str(el).strip() for el in elements if str(el).strip()]
            if not values:
                return None
            return ExtractionResult(field_name, values[0] if len(values) == 1 else values, self.strategy, confidence=0.80)
        except Exception:
            return None
