from enum import Enum
from typing import Optional
from dataclasses import dataclass


class FailureType(str, Enum):
    element_missing = "element_missing"
    wrong_value = "wrong_value"
    type_mismatch = "type_mismatch"
    empty_result = "empty_result"
    schema_violation = "schema_violation"
    quality_drop = "quality_drop"


@dataclass
class FailureReport:
    field_name: str
    failure_type: FailureType
    expected: Optional[str] = None
    actual: Optional[str] = None
    drift_score: float = 0.0
    dom_region: Optional[str] = None


def classify_failure(
    field_name: str,
    extracted_value: Optional[str],
    expected_value: Optional[str],
    quality_score: float,
) -> FailureReport:
    if extracted_value is None or extracted_value.strip() == "":
        return FailureReport(
            field_name=field_name,
            failure_type=FailureType.empty_result,
            expected=expected_value,
            actual=extracted_value,
            drift_score=1.0,
        )

    if quality_score < 0.4:
        return FailureReport(
            field_name=field_name,
            failure_type=FailureType.quality_drop,
            expected=expected_value,
            actual=extracted_value,
            drift_score=1.0 - quality_score,
        )

    if expected_value and extracted_value != expected_value:
        return FailureReport(
            field_name=field_name,
            failure_type=FailureType.wrong_value,
            expected=expected_value,
            actual=extracted_value,
            drift_score=0.5,
        )

    return FailureReport(
        field_name=field_name,
        failure_type=FailureType.empty_result,
        expected=expected_value,
        actual=extracted_value,
        drift_score=0.0,
    )
