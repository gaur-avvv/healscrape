import logging
from typing import Optional
from bs4 import BeautifulSoup
from app.core.extraction.router import ExtractionRouter
from app.core.quality.scoring import score_extraction
from app.core.quality.contracts import EntitySchema
from app.core.intelligence.fingerprints import compute_fingerprint, compute_drift
from app.core.intelligence.drift import calculate_drift
from app.core.healing.detector import classify_failure
from app.core.healing.candidates import generate_candidates
from app.core.healing.ranker import rank_candidates
from app.core.healing.shadow import shadow_validate
from app.repositories import StrategyRepository, RepairEventRepository, SnapshotRepository
from app.database.models import StrategyTypeEnum

logger = logging.getLogger("healscrape.orchestrator")


class ScrapeResult:
    def __init__(self):
        self.status: str = "success"
        self.data: dict = {}
        self.strategy_used: str = ""
        self.quality_score: float = 0.0
        self.fingerprint: str = ""
        self.healed: bool = False
        self.healed_fields: list[str] = []
        self.repair_event_id: Optional[str] = None


class HealScrapeOrchestrator:
    def __init__(
        self,
        strategy_repo: StrategyRepository,
        repair_repo: RepairEventRepository,
        snapshot_repo: SnapshotRepository,
        schema: EntitySchema,
        fields: dict[str, dict],
    ):
        self.strategy_repo = strategy_repo
        self.repair_repo = repair_repo
        self.snapshot_repo = snapshot_repo
        self.schema = schema
        self.fields = fields
        self.router = ExtractionRouter()

    async def run(self, html: str, url: str, site_id: str) -> ScrapeResult:
        soup = BeautifulSoup(html, "lxml")
        result = ScrapeResult()

        old_snapshot = await self.snapshot_repo.get_latest(site_id)
        new_fingerprint = compute_fingerprint(html)

        extraction = self.router.extract_all(soup, self.fields)
        data = {k: v.value for k, v in extraction.items()}
        quality = score_extraction(data, self.schema)

        result.data = data
        result.quality_score = quality.score
        result.fingerprint = new_fingerprint

        if old_snapshot and old_snapshot.fingerprint:
            drift = calculate_drift("page", old_snapshot.fingerprint, new_fingerprint)
            if drift.significant and not quality.valid:
                result = await self._heal(soup, html, site_id, data, quality.score, result, drift.drift_score)
            elif quality.valid and extraction:
                first_key = next(iter(extraction), None)
                if first_key:
                    result.strategy_used = extraction[first_key].strategy

        await self.snapshot_repo.save(
            site_id=site_id,
            url=url,
            raw_html=html[:50000],
            extracted_data=data,
            quality_score=quality.score,
            fingerprint=new_fingerprint,
        )

        if result.healed and result.repair_event_id:
            pass

        return result

    async def _heal(
        self,
        soup: BeautifulSoup,
        html: str,
        site_id: str,
        old_data: dict,
        old_quality: float,
        result: ScrapeResult,
        drift_score: float,
    ) -> ScrapeResult:
        result.status = "healing"
        result.healed = True

        for field_name in self.fields:
            old_value = old_data.get(field_name)
            expected = self._get_expected_value(field_name)
            failure = classify_failure(field_name, old_value, expected, old_quality)

            if failure.drift_score > 0:
                candidates = generate_candidates(field_name, "css", None, [])
                ranked = rank_candidates(candidates)

                healed_for_field = False
                for candidate in ranked:
                    shadow = await shadow_validate(
                        soup, self.fields, self.schema, old_data,
                        {"field_name": field_name, **candidate.config},
                        candidate.strategy_type,
                    )
                    if shadow.improved:
                        result.healed_fields.append(field_name)
                        result.data[field_name] = shadow.new_value
                        result.quality_score = shadow.new_score
                        healed_for_field = True

                        repair = await self.repair_repo.create(
                            site_id=site_id,
                            field_name=field_name,
                            failure_type=failure.failure_type.value,
                            drift_score=drift_score,
                            status="healed",
                            explanation=f"Selector for '{field_name}' broke. Healed via {candidate.strategy_type}: {candidate.description}",
                            quality_before=old_quality,
                            quality_after=shadow.new_score,
                        )
                        result.repair_event_id = repair.id
                        break

                if not healed_for_field:
                    await self.repair_repo.create(
                        site_id=site_id,
                        field_name=field_name,
                        failure_type=failure.failure_type.value,
                        drift_score=drift_score,
                        status="failed",
                        explanation=f"Could not heal '{field_name}'. All repair candidates failed shadow validation.",
                        quality_before=old_quality,
                        quality_after=old_quality,
                    )

        if result.healed_fields:
            result.status = "healed"
        else:
            result.status = "healing_failed"

        return result

    def _get_expected_value(self, field_name: str) -> Optional[str]:
        for field in self.schema.fields:
            if field.name == field_name:
                return field.default_value if hasattr(field, 'default_value') else None
        return None
