from dataclasses import dataclass
from typing import Optional


@dataclass
class RepairCandidate:
    strategy_type: str
    config: dict
    confidence: float
    description: str


def generate_candidates(
    field_name: str,
    failed_strategy: str,
    dom_region: Optional[str],
    historical_configs: list[dict],
) -> list[RepairCandidate]:
    candidates = []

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

    if dom_region:
        candidates.append(RepairCandidate(
            strategy_type="css",
            config={"css_selector": f"[class*='{field_name[:4]}']"},
            confidence=0.5,
            description=f"Partial class match for {field_name}",
        ))

    return candidates
