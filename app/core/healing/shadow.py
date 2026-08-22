from dataclasses import dataclass
from typing import Optional
from bs4 import BeautifulSoup
from app.core.extraction.router import ExtractionRouter
from app.core.quality.scoring import score_extraction
from app.core.quality.contracts import EntitySchema


@dataclass
class ShadowResult:
    old_score: float
    new_score: float
    improved: bool
    new_strategy_type: str
    old_value: Optional[str]
    new_value: Optional[str]


async def shadow_validate(
    soup: BeautifulSoup,
    fields: dict,
    schema: EntitySchema,
    old_result: Optional[dict],
    candidate_config: dict,
    candidate_strategy: str,
) -> ShadowResult:
    router = ExtractionRouter()
    new_result = router.extract_all(soup, {candidate_config.get("field_name", ""): candidate_config})

    new_data = {k: v.value for k, v in new_result.items()}
    old_data = old_result if old_result else {}

    old_score = score_extraction(old_data, schema).score if old_data else 0.0
    new_score = score_extraction(new_data, schema).score if new_data else 0.0

    field_name = candidate_config.get("field_name", "")
    old_val = old_data.get(field_name)
    new_val = new_data.get(field_name)

    return ShadowResult(
        old_score=old_score,
        new_score=new_score,
        improved=new_score > old_score,
        new_strategy_type=candidate_strategy,
        old_value=old_val,
        new_value=new_val,
    )
