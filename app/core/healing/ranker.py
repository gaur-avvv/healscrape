from typing import Optional
from app.core.healing.candidates import RepairCandidate


def rank_candidates(
    candidates: list[RepairCandidate],
    historical_scores: Optional[dict[str, float]] = None,
) -> list[RepairCandidate]:
    if not historical_scores:
        return sorted(candidates, key=lambda c: c.confidence, reverse=True)

    def score(c: RepairCandidate) -> float:
        hist_bonus = historical_scores.get(c.strategy_type, 0.0)
        return c.confidence * 0.7 + hist_bonus * 0.3

    return sorted(candidates, key=score, reverse=True)
