import logging
import re
from dataclasses import dataclass, field
from typing import Any, Optional

logger = logging.getLogger("healscrape.validation")


@dataclass
class ValidationResult:
    is_valid: bool
    field_name: str
    expected_type: str
    actual_value: Any
    error: Optional[str] = None


@dataclass
class ValidationReport:
    all_valid: bool
    results: list[ValidationResult] = field(default_factory=list)
    broken_fields: list[str] = field(default_factory=list)

    @property
    def has_critical_failure(self) -> bool:
        return len(self.broken_fields) > 0


FIELD_PATTERNS = {
    "price": re.compile(r"^\$?[\d,]+\.?\d*$|^\$?[\d,]+$"),
    "name": re.compile(r"^.{1,200}$"),
    "image": re.compile(r"^https?://.*\.(jpg|jpeg|png|gif|webp|svg)|^data:image.*"),
    "url": re.compile(r"^https?://.*"),
    "description": re.compile(r"^.*$"),
    "string": re.compile(r"^.*$"),
    "number": re.compile(r"^-?[\d,]+\.?\d*$"),
    "boolean": re.compile(r"^(true|false|0|1|yes|no)$", re.IGNORECASE),
}


def validate_field(field_name: str, value: Any, expected_type: str) -> ValidationResult:
    if value is None:
        return ValidationResult(
            is_valid=False, field_name=field_name, expected_type=expected_type,
            actual_value=None, error=f"Field '{field_name}' returned null"
        )

    str_val = str(value).strip()

    if not str_val:
        return ValidationResult(
            is_valid=False, field_name=field_name, expected_type=expected_type,
            actual_value=str_val, error=f"Field '{field_name}' returned empty string"
        )

    pattern = FIELD_PATTERNS.get(expected_type, FIELD_PATTERNS.get("string"))

    if pattern and not pattern.match(str_val):
        return ValidationResult(
            is_valid=False, field_name=field_name, expected_type=expected_type,
            actual_value=str_val,
            error=f"Type mismatch for '{field_name}': expected {expected_type}, got '{str_val[:50]}'"
        )

    if expected_type == "price":
        cleaned = re.sub(r"[^\d.,]", "", str_val)
        if not re.search(r"\d", cleaned):
            return ValidationResult(
                is_valid=False, field_name=field_name, expected_type=expected_type,
                actual_value=str_val,
                error=f"Price field '{field_name}' contains no numeric value: '{str_val}'"
            )

    return ValidationResult(
        is_valid=True, field_name=field_name, expected_type=expected_type,
        actual_value=str_val
    )


def validate_extraction(data: dict, field_types: dict[str, str]) -> ValidationReport:
    report = ValidationReport(all_valid=True)

    for field_name, expected_type in field_types.items():
        value = data.get(field_name)
        result = validate_field(field_name, value, expected_type)
        report.results.append(result)

        if not result.is_valid:
            report.all_valid = False
            report.broken_fields.append(field_name)
            logger.warning(f"[VALIDATION] {result.error}")

    return report


def detect_data_corruption(data: dict, field_types: dict[str, str]) -> list[str]:
    issues = []

    for field_name, expected_type in field_types.items():
        value = data.get(field_name)

        if value is None or str(value).strip() == "":
            issues.append(f"MISSING: {field_name} is null/empty")
            continue

        str_val = str(value)

        if expected_type == "price" and re.search(r"[a-zA-Z]{4,}", str_val):
            issues.append(f"CORRUPTION: price field '{field_name}' contains text: '{str_val[:30]}'")

        if expected_type == "name" and re.search(r"<[^>]+>", str_val):
            issues.append(f"CORRUPTION: name field '{field_name}' contains HTML tags")

        if expected_type == "number" and not re.search(r"\d", str_val):
            issues.append(f"CORRUPTION: number field '{field_name}' has no digits: '{str_val[:30]}'")

    return issues
