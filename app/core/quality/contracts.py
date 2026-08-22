from pydantic import BaseModel, Field
from typing import Any
from enum import Enum


class FieldType(str, Enum):
    string = "string"
    number = "number"
    price = "price"
    url = "url"
    image = "image"
    list = "list"


class FieldSchema(BaseModel):
    name: str
    field_type: FieldType
    nullable: bool = False
    pattern: str | None = None
    min_value: float | None = None
    max_value: float | None = None
    min_length: int | None = None
    max_length: int | None = None


class EntitySchema(BaseModel):
    entity_type: str
    fields: list[FieldSchema]


class ValidationResult(BaseModel):
    valid: bool
    score: float = Field(ge=0.0, le=1.0)
    errors: list[str] = []
