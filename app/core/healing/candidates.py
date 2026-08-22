from dataclasses import dataclass
from typing import Optional
from app.core.intelligence.similarity import compute_element_fingerprint, compute_similarity


@dataclass
class RepairCandidate:
    strategy_type: str
    config: dict
    confidence: float
    description: str
    uses_fingerprint: bool = False


def generate_candidates(
    field_name: str,
    failed_strategy: str,
    dom_region: Optional[str],
    historical_configs: list[dict],
    reference_fingerprint: Optional[object] = None,
    candidate_elements: Optional[list] = None,
) -> list[RepairCandidate]:
    candidates = []

    if reference_fingerprint and candidate_elements:
        from bs4 import BeautifulSoup
        for elem_str in candidate_elements[:10]:
            try:
                soup = BeautifulSoup(elem_str, "lxml")
                for el in soup.find_all(True):
                    fp = compute_element_fingerprint(el)
                    sim = compute_similarity(reference_fingerprint, fp)
                    if sim >= 0.5:
                        selector = _build_selector(el)
                        candidates.append(RepairCandidate(
                            strategy_type="css",
                            config={"css_selector": selector, "field_name": field_name},
                            confidence=min(0.9, sim + 0.2),
                            description=f"Fingerprint-matched element (similarity: {sim:.2f})",
                            uses_fingerprint=True,
                        ))
            except Exception:
                continue

    strategy_fallbacks = {
        "api": [("jsonld", {}), ("css", {"css_selector": f"[data-{field_name}]"})],
        "jsonld": [("css", {"css_selector": f"[data-{field_name}]"}), ("semantic", {})],
        "css": [("xpath", {"xpath": f"//*[contains(@class, '{field_name}')]"}), ("semantic", {})],
        "xpath": [("css", {"css_selector": f".{field_name}"})],
        "spa_state": [("jsonld", {}), ("semantic", {})],
        "semantic": [],
    }

    for strategy_type, config in strategy_fallbacks.get(failed_strategy, []):
        candidates.append(RepairCandidate(
            strategy_type=strategy_type,
            config=config,
            confidence=0.6,
            description=f"Fallback to {strategy_type} for {field_name}",
        ))

    for hist_config in historical_configs[:3]:
        candidates.append(RepairCandidate(
            strategy_type=hist_config.get("strategy_type", "css"),
            config=hist_config.get("config", {}),
            confidence=0.75,
            description=f"Historical {hist_config.get('strategy_type')} config for {field_name}",
        ))

    return sorted(candidates, key=lambda c: c.confidence, reverse=True)


def _build_selector(element) -> str:
    parts = []
    current = element
    while current and hasattr(current, 'name') and current.name:
        if current.get('id'):
            parts.append(f"#{current.get('id')}")
            break
        tag = current.name
        classes = current.get('class', [])
        if classes:
            classes = [c for c in classes if c.strip()][:2]
            if classes:
                tag += '.' + '.'.join(classes)
        parts.append(tag)
        parent = current.parent if hasattr(current, 'parent') else None
        current = parent
        if len(parts) >= 4:
            break
    return " > ".join(reversed(parts))
