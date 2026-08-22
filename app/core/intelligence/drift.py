from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class DriftReport:
    field_name: str
    drift_score: float
    old_fingerprint: str
    new_fingerprint: str
    old_value: Optional[str]
    new_value: Optional[str]
    timestamp: datetime
    significant: bool


def calculate_drift(
    field_name: str,
    old_fingerprint: str,
    new_fingerprint: str,
    old_value: Optional[str] = None,
    new_value: Optional[str] = None,
    threshold: float = 0.3,
) -> DriftReport:
    if old_fingerprint == new_fingerprint:
        drift_score = 0.0
    else:
        max_len = max(len(old_fingerprint), len(new_fingerprint))
        if max_len == 0:
            drift_score = 0.0
        else:
            matches = sum(1 for a, b in zip(old_fingerprint, new_fingerprint) if a == b)
            drift_score = 1.0 - (matches / max_len)

    return DriftReport(
        field_name=field_name,
        drift_score=round(drift_score, 3),
        old_fingerprint=old_fingerprint,
        new_fingerprint=new_fingerprint,
        old_value=old_value,
        new_value=new_value,
        timestamp=datetime.utcnow(),
        significant=drift_score >= threshold,
    )
