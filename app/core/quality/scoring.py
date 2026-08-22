from typing import Any
from app.core.quality.contracts import EntitySchema, ValidationResult
from app.core.quality.schema import validate_value


def score_extraction(data: dict[str, Any], schema: EntitySchema) -> ValidationResult:
    errors = []
    total = len(schema.fields)
    if total == 0:
        return ValidationResult(valid=True, score=1.0, errors=[])

    passed = 0
    for field in schema.fields:
        value = data.get(field.name)
        valid, field_errors = validate_value(value, field)
        if valid:
            passed += 1
        else:
            errors.extend(field_errors)

    completeness = sum(1 for f in schema.fields if data.get(f.name) is not None) / total
    validity = passed / total
    score = 0.6 * validity + 0.4 * completeness

    return ValidationResult(
        valid=score >= 0.6,
        score=round(score, 3),
        errors=errors,
    )
