from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from typing import Optional
from pydantic import BaseModel
from datetime import datetime
from app.database import async_session, get_db
from app.database.models import Site, Strategy, RepairEvent, Snapshot, StrategyTypeEnum
from app.repositories import StrategyRepository, RepairEventRepository, SnapshotRepository
from app.core.orchestrator import HealScrapeOrchestrator
from app.core.quality.contracts import EntitySchema, FieldSchema, FieldType
from app.core.collection.transport import Transport
from app.config import get_settings

router = APIRouter()
settings = get_settings()


class SiteOut(BaseModel):
    id: str
    name: str
    url: str
    active: bool
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class StrategyOut(BaseModel):
    id: str
    site_id: str
    strategy_type: str
    priority: int
    active: bool
    success_count: int
    failure_count: int
    avg_quality_score: float

    class Config:
        from_attributes = True


class RepairEventOut(BaseModel):
    id: str
    site_id: str
    field_name: Optional[str] = None
    failure_type: str
    drift_score: Optional[float] = None
    status: str
    explanation: Optional[str] = None
    quality_before: Optional[float] = None
    quality_after: Optional[float] = None
    created_at: datetime

    class Config:
        from_attributes = True


class SnapshotOut(BaseModel):
    id: str
    site_id: str
    url: str
    extracted_data: Optional[dict] = None
    quality_score: Optional[float] = None
    fingerprint: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class BenchmarkResult(BaseModel):
    total_mutations: int
    recovered: int
    recovery_rate: float


@router.get("/health")
async def health():
    return {"status": "ok", "service": "healscrape"}


@router.get("/sites", response_model=list[SiteOut])
async def list_sites():
    async with async_session() as session:
        result = await session.execute(select(Site).where(Site.active == True))
        return list(result.scalars().all())


@router.get("/sites/{site_id}/strategies", response_model=list[StrategyOut])
async def get_strategies(site_id: str):
    async with async_session() as session:
        result = await session.execute(
            select(Strategy).where(Strategy.site_id == site_id, Strategy.active == True)
        )
        return list(result.scalars().all())


@router.get("/sites/{site_id}/repairs", response_model=list[RepairEventOut])
async def get_repairs(site_id: str):
    async with async_session() as session:
        result = await session.execute(
            select(RepairEvent)
            .where(RepairEvent.site_id == site_id)
            .order_by(RepairEvent.created_at.desc())
            .limit(50)
        )
        return list(result.scalars().all())


@router.get("/sites/{site_id}/snapshots", response_model=list[SnapshotOut])
async def get_snapshots(site_id: str):
    async with async_session() as session:
        result = await session.execute(
            select(Snapshot)
            .where(Snapshot.site_id == site_id)
            .order_by(Snapshot.created_at.desc())
            .limit(20)
        )
        return list(result.scalars().all())


@router.post("/sites/{site_id}/scrape")
async def trigger_scrape(site_id: str):
    from app.workers.scheduler import run_scrape_job
    import asyncio

    async with async_session() as session:
        result = await session.execute(select(Site).where(Site.id == site_id))
        site = result.scalar_one_or_none()
        if not site:
            return {"status": "error", "message": "Site not found"}

    asyncio.create_task(run_scrape_job(site.url, site.name, site_id))
    return {"status": "triggered", "site_id": site_id}


@router.post("/sites/{site_id}/mutate")
async def inject_mutation(site_id: str, mutation_type: str = "class_rename"):
    from app.demo.chaos_benchmark import mutate_html, MUTATION_TYPES
    import random

    if mutation_type not in MUTATION_TYPES:
        mutation_type = random.choice(MUTATION_TYPES)

    async with async_session() as session:
        result = await session.execute(
            select(Snapshot).where(Snapshot.site_id == site_id).order_by(Snapshot.created_at.desc()).limit(1)
        )
        snapshot = result.scalar_one_or_none()
        if not snapshot:
            return {"status": "error", "message": "No snapshot found for this site"}

    mutated_html, mutated_element = mutate_html(snapshot.raw_html or "<html></html>", mutation_type)

    from app.workers.scheduler import run_scrape_job
    import asyncio
    asyncio.create_task(run_scrape_job(snapshot.url, site_id=site_id))

    return {"status": "mutated", "site_id": site_id, "mutation_type": mutation_type, "mutated_element": mutated_element}


@router.get("/benchmark")
async def get_benchmark():
    from app.benchmark import run_chaos_benchmark
    from app.core.quality.contracts import EntitySchema, FieldSchema, FieldType

    sample_html = """<html><body>
    <h1 class="product-title">Demo Product</h1>
    <span class="price">$29.99</span>
    <img class="product-image" src="https://example.com/img.jpg" />
    <div class="description">A great product description.</div>
    </body></html>"""

    fields = {
        "name": {"css_selector": ".product-title"},
        "price": {"css_selector": ".price"},
        "image": {"css_selector": ".product-image"},
    }

    schema = EntitySchema(
        entity_type="product",
        fields=[
            FieldSchema(name="name", field_type=FieldType.string, nullable=False),
            FieldSchema(name="price", field_type=FieldType.price, nullable=False),
            FieldSchema(name="image", field_type=FieldType.image, nullable=True),
        ],
    )

    result = await run_chaos_benchmark(sample_html, fields, schema, iterations=20)
    return BenchmarkResult(
        total_mutations=result["total_mutations"],
        recovered=result["recovered"],
        recovery_rate=result["recovery_rate"],
    )
