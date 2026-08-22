import re
from typing import Any
from app.core.quality.contracts import FieldSchema, ValidationResult


def validate_value(value: Any, field: FieldSchema) -> tuple[bool, list[str]]:
    errors = []
    if value is None or value == "":
        if not field.nullable:
            return False, [f"{field.name} is null but not nullable"]
        return True, []

    if field.field_type.value == "number" or field.field_type.value == "price":
        try:
            num = float(str(value).replace("$", "").replace(",", "").strip())
            if field.min_value is not None and num < field.min_value:
                errors.append(f"{field.name} value {num} below min {field.min_value}")
            if field.max_value is not None and num > field.max_value:
                errors.append(f"{field.name} value {num} above max {field.max_value}")
        except (ValueError, TypeError):
            errors.append(f"{field.name} is not a valid number: {value}")

    if isinstance(value, str):
        if field.min_length is not None and len(value) < field.min_length:
            errors.append(f"{field.name} length {len(value)} below min {field.min_length}")
        if field.max_length is not None and len(value) > field.max_length:
            errors.append(f"{field.name} length {len(value)} above max {field.max_length}")
        if field.pattern is not None and not re.search(field.pattern, value):
            errors.append(f"{field.name} does not match pattern {field.pattern}")

    if field.field_type.value == "url":
        if not value.startswith(("http://", "https://")):
            errors.append(f"{field.name} is not a valid URL: {value}")

    return len(errors) == 0, errors
