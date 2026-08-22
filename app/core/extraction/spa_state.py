import json
from typing import Optional
from bs4 import BeautifulSoup
from app.core.extraction.base import BaseExtractor, ExtractionResult


class SPAStateExtractor(BaseExtractor):
    strategy = "spa_state"

    def extract(self, soup: BeautifulSoup, field_name: str, field_config: dict) -> Optional[ExtractionResult]:
        state_key = field_config.get("state_key")
        if not state_key:
            return None
        scripts = soup.find_all("script")
        for script in scripts:
            if script.string and state_key in script.string:
                try:
                    match_str = script.string
                    idx = match_str.index(state_key)
                    sub = match_str[idx:idx + 2000]
                    brace_count = 0
                    start = None
                    for i, ch in enumerate(sub):
                        if ch == '{':
                            if brace_count == 0:
                                start = i
                            brace_count += 1
                        elif ch == '}':
                            brace_count -= 1
                            if brace_count == 0 and start is not None:
                                obj_str = sub[start:i + 1]
                                data = json.loads(obj_str)
                                value = self._deep_get(data, state_key)
                                if value is not None:
                                    return ExtractionResult(field_name, value, self.strategy, confidence=0.75)
                                break
                except (json.JSONDecodeError, ValueError):
                    continue
        return None

    def _deep_get(self, data: dict, key: str):
        if key in data:
            return data[key]
        for v in data.values():
            if isinstance(v, dict):
                result = self._deep_get(v, key)
                if result is not None:
                    return result
        return None
