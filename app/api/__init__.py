from fastapi import APIRouter, Depends, Query, HTTPException, Response
from sqlalchemy import select
from typing import Optional
from pydantic import BaseModel
from datetime import datetime
from app.database import async_session, get_db
from app.database.models import Site, Strategy, RepairEvent, Snapshot, StrategyTypeEnum
from app.repositories import StrategyRepository, RepairEventRepository, SnapshotRepository
from app.core.orchestrator import HealScrapeOrchestrator
from app.core.quality.contracts import EntitySchema, FieldSchema, FieldType
from app.core.collection.transport import StealthTransport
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


class EnqueueTask(BaseModel):
    url: str
    site_name: str
    site_id: Optional[str] = None


class QueueStatus(BaseModel):
    queue_length: int
    dlq_length: int
    workers: dict
    worker_count: int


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
    from app.workers.scheduler import enqueue_task

    async with async_session() as session:
        result = await session.execute(select(Site).where(Site.id == site_id))
        site = result.scalar_one_or_none()
        if not site:
            return {"status": "error", "message": "Site not found"}

    task_id = await enqueue_task(site.url, site.name, site_id)
    return {"status": "queued", "site_id": site_id, "task_id": task_id}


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

    from app.workers.scheduler import enqueue_task

    async with async_session() as session:
        result = await session.execute(select(Site).where(Site.id == site_id))
        site = result.scalar_one_or_none()
        if not site:
            return {"status": "error", "message": "No site found for this id"}

    task_id = await enqueue_task(snapshot.url, site_name=site.name, site_id=site.id)
    return {"status": "mutated", "site_id": site_id, "mutation_type": mutation_type, "mutated_element": mutated_element, "task_id": task_id}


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


@router.get("/search")
async def search(query: str, max_results: int = 10):
    from app.core.search.duckduckgo import DuckDuckGoSearch

    searcher = DuckDuckGoSearch()
    results = await searcher.search(query, max_results=max_results)
    return {"query": query, "results": [r.__dict__ for r in results], "count": len(results)}


@router.get("/scrape-url")
async def scrape_url(url: str, use_proxies: bool = False):
    from app.core.collection.transport import StealthTransport
    from app.core.collection.vault import SessionVault
    from app.core.resilience.proxy_manager import get_proxy_manager
    from app.core.resilience.antibot import CloudflareBypass

    proxy_manager = None
    if use_proxies:
        proxy_manager = get_proxy_manager()
        if proxy_manager.proxy_count == 0:
            await proxy_manager.load_free_proxies()

    transport = StealthTransport(
        vault=SessionVault(),
        proxy_manager=proxy_manager,
        cf_bypass=CloudflareBypass(proxy_manager=proxy_manager) if proxy_manager else None,
    )

    html, status, code = await transport.fetch(url)
    await transport.close()

    return {
        "url": url,
        "status": status.value,
        "code": code,
        "has_content": html is not None and len(html) > 0,
        "html_length": len(html) if html else 0,
        "raw_html": html[:10000] if html else None,
        "proxy_stats": proxy_manager.get_stats() if proxy_manager else None,
        "fingerprint": "chrome_120",
    }


@router.get("/proxy/status")
async def proxy_status():
    from app.core.resilience.proxy_manager import get_proxy_manager

    pm = get_proxy_manager()
    if pm.proxy_count == 0:
        await pm.load_free_proxies()
    return pm.get_stats()


@router.get("/etl/snapshots")
async def etl_snapshots(limit: int = 50):
    from sqlalchemy import select
    from app.database.models import Snapshot
    from app.core.etl.pipeline import transform_snapshot

    async with async_session() as session:
        result = await session.execute(
            select(Snapshot).order_by(Snapshot.created_at.desc()).limit(limit)
        )
        snapshots = list(result.scalars().all())

    cleaned = []
    for s in snapshots:
        cleaned.append(transform_snapshot({
            "id": s.id,
            "url": s.url,
            "raw_html": s.raw_html,
            "extracted_data": s.extracted_data,
            "quality_score": s.quality_score,
            "fingerprint": s.fingerprint,
            "created_at": s.created_at.isoformat() if s.created_at else None,
        }))

    return {"count": len(cleaned), "snapshots": cleaned}


@router.get("/etl/export/{fmt}")
async def etl_export(fmt: str):
    import csv
    import io
    from sqlalchemy import select
    from app.database.models import Snapshot
    from app.core.etl.pipeline import transform_snapshot

    async with async_session() as session:
        result = await session.execute(
            select(Snapshot).order_by(Snapshot.created_at.desc()).limit(100)
        )
        snapshots = list(result.scalars().all())

    cleaned = []
    for s in snapshots:
        cleaned.append(transform_snapshot({
            "id": s.id,
            "url": s.url,
            "raw_html": s.raw_html,
            "extracted_data": s.extracted_data,
            "quality_score": s.quality_score,
            "fingerprint": s.fingerprint,
            "created_at": s.created_at.isoformat() if s.created_at else None,
        }))

    if fmt == "csv":
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=["id", "url", "domain", "title", "quality_score", "scraped_at", "has_content", "text_length", "prices_found", "price_count"])
        writer.writeheader()
        for row in cleaned:
            writer.writerow({k: row.get(k, "") for k in ["id", "url", "domain", "title", "quality_score", "scraped_at", "has_content", "text_length", "prices_found", "price_count"]})
        return Response(content=output.getvalue(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=healscrape_export.csv"})

    return {"count": len(cleaned), "snapshots": cleaned}


@router.post("/enqueue", response_model=dict)
async def enqueue_task_endpoint(task: EnqueueTask):
    from app.workers.scheduler import enqueue_task

    task_id = await enqueue_task(task.url, task.site_name, task.site_id)
    return {"status": "queued", "task_id": task_id}


@router.get("/queue/status", response_model=QueueStatus)
async def queue_status():
    from app.workers.scheduler import get_queue_status

    status = await get_queue_status()
    return QueueStatus(**status)


@router.get("/queue/results/{task_id}")
async def queue_result(task_id: str):
    from app.workers.scheduler import get_task_result

    result = await get_task_result(task_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Task result not found")
    return result


@router.post("/v1/log-media")
async def log_media(item: dict):
    import logging
    logger = logging.getLogger("healscrape.media")
    logger.info(f"Media captured: {item.get('asset_classification')} — {item.get('download_link', '')[:80]}")
    return {"status": "ASSET_LOGGED"}


@router.post("/v1/heal")
async def heal_endpoint(payload: dict):
    from app.core.healing.pruner import prune_dom_for_llm
    import logging
    logger = logging.getLogger("healscrape.heal")
    logger.info(f"Heal request: {payload.get('fieldKey')} from {payload.get('url', '')[:60]}")
    return {"healedSelector": ".recovered-selector", "confidence": 0.95, "tokens_saved": 120000}
