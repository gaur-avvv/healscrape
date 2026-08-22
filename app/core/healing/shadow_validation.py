import hashlib
import logging
from dataclasses import dataclass, field
from typing import Any, Optional
from bs4 import BeautifulSoup

logger = logging.getLogger("healscrape.shadow")


@dataclass
class StructuralFingerprint:
    tag_name: str = ""
    parent_tag_name: str = ""
    sibling_position_index: int = 0
    class_names: list[str] = field(default_factory=list)
    id_attribute: str = ""
    text_content_hash: str = ""
    depth: int = 0


@dataclass
class DriftReport:
    drift_detected: bool
    structural_integrity_score: float
    drift_points: int
    details: list[str] = field(default_factory=list)


def compute_structural_fingerprint(soup: BeautifulSoup, selector: str) -> Optional[StructuralFingerprint]:
    try:
        node = soup.select_one(selector)
        if not node:
            return None

        parent = node.parent
        siblings = list(parent.children) if parent else []
        sibling_idx = next((i for i, s in enumerate(siblings) if s is node), 0)

        text = node.text.strip()
        text_hash = hashlib.md5(text.encode()).hexdigest()[:12]

        return StructuralFingerprint(
            tag_name=node.name or "",
            parent_tag_name=parent.name if parent else "",
            sibling_position_index=sibling_idx,
            class_names=node.get("class", []),
            id_attribute=node.get("id", ""),
            text_content_hash=text_hash,
            depth=len(list(node.parents)),
        )
    except Exception as e:
        logger.error(f"Structural fingerprint computation failed: {e}")
        return None


def check_structural_drift(
    old_fp: Optional[StructuralFingerprint],
    new_fp: Optional[StructuralFingerprint],
) -> DriftReport:
    if old_fp is None or new_fp is None:
        return DriftReport(
            drift_detected=True,
            structural_integrity_score=0.0,
            drift_points=100,
            details=["Missing structural fingerprint — treating as significant drift"],
        )

    drift_points = 0
    details = []

    if old_fp.tag_name != new_fp.tag_name:
        drift_points += 40
        details.append(f"Tag changed: <{old_fp.tag_name}> → <{new_fp.tag_name}>")

    if old_fp.parent_tag_name != new_fp.parent_tag_name:
        drift_points += 30
        details.append(f"Parent tag changed: <{old_fp.parent_tag_name}> → <{new_fp.parent_tag_name}>")

    if abs(old_fp.sibling_position_index - new_fp.sibling_position_index) > 2:
        drift_points += 20
        details.append(f"Sibling position shifted: {old_fp.sibling_position_index} → {new_fp.sibling_position_index}")

    if old_fp.id_attribute and old_fp.id_attribute != new_fp.id_attribute:
        drift_points += 15
        details.append(f"ID attribute changed: #{old_fp.id_attribute} → #{new_fp.id_attribute}")

    old_classes = set(old_fp.class_names)
    new_classes = set(new_fp.class_names)
    class_overlap = len(old_classes & new_classes) / max(len(old_classes | new_classes), 1)
    if class_overlap < 0.5:
        drift_points += 25
        details.append(f"Class overlap dropped to {class_overlap:.0%}")

    structural_integrity_score = max(0.0, 100.0 - drift_points)
    drift_detected = structural_integrity_score < 70

    if drift_detected:
        logger.warning(
            f"[Shadow Validation] Structural drift detected! "
            f"Integrity: {structural_integrity_score:.0f}% | Drift points: {drift_points}"
        )
        for d in details:
            logger.warning(f"  → {d}")
    else:
        logger.info(f"[Shadow Validation] Structural Integrity: {structural_integrity_score:.0f}%")

    return DriftReport(
        drift_detected=drift_detected,
        structural_integrity_score=structural_integrity_score,
        drift_points=drift_points,
        details=details,
    )


def continuous_shadow_validate(
    old_fp: Optional[StructuralFingerprint],
    new_fp: Optional[StructuralFingerprint],
    integrity_threshold: float = 70.0,
) -> bool:
    report = check_structural_drift(old_fp, new_fp)
    should_reheal = report.structural_integrity_score < integrity_threshold

    if should_reheal:
        logger.warning(
            f"[Shadow Validation] Integrity {report.structural_integrity_score:.0f}% "
            f"below threshold {integrity_threshold:.0f}%. Triggering proactive healing."
        )

    return should_reheal
