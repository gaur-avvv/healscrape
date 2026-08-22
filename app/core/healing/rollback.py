from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class StrategyVersionRecord:
    version: int
    strategy_type: str
    config: dict
    quality_score: float
    created_at: datetime = field(default_factory=datetime.utcnow)


class StrategyVersionStore:
    def __init__(self):
        self._versions: dict[str, list[StrategyVersionRecord]] = {}

    def push(self, strategy_id: str, strategy_type: str, config: dict, quality_score: float) -> int:
        versions = self._versions.setdefault(strategy_id, [])
        version = len(versions) + 1
        versions.append(StrategyVersionRecord(
            version=version,
            strategy_type=strategy_type,
            config=config,
            quality_score=quality_score,
        ))
        return version

    def rollback(self, strategy_id: str, target_version: Optional[int] = None) -> Optional[StrategyVersionRecord]:
        versions = self._versions.get(strategy_id, [])
        if not versions:
            return None
        if target_version is None:
            return versions[-1]
        for v in reversed(versions):
            if v.version == target_version:
                return v
        return None

    def get_history(self, strategy_id: str) -> list[StrategyVersionRecord]:
        return list(self._versions.get(strategy_id, []))


_version_store = StrategyVersionStore()


def get_version_store() -> StrategyVersionStore:
    return _version_store
