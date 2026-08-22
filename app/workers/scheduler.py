import asyncio
import logging
from app.core.collection.transport import Transport
from app.core.orchestrator import HealScrapeOrchestrator
from app.core.quality.contracts import EntitySchema, FieldSchema, FieldType
from app.database import async_session
from app.database.models import Site, StrategyTypeEnum
from app.repositories import StrategyRepository, RepairEventRepository, SnapshotRepository

logger = logging.getLogger("healscrape.worker")

DEMO_SCHEMA = EntitySchema(
    entity_type="product",
    fields=[
        FieldSchema(name="name", field_type=FieldType.string, nullable=False),
        FieldSchema(name="price", field_type=FieldType.price, nullable=False),
        FieldSchema(name="image", field_type=FieldType.image, nullable=True),
    ],
)

DEMO_FIELDS = {
    "name": {"css_selector": "h1"},
    "price": {"css_selector": ".price"},
    "image": {"css_selector": "img"},
}


async def run_scrape_job(url: str, site_name: str, site_id: str | None = None):
    logger.info(f"Scraping {url}")
    transport = Transport()

    async with async_session() as session:
        from sqlalchemy import select
        if site_id is None:
            stmt = select(Site).where(Site.name == site_name)
            result = await session.execute(stmt)
            site = result.scalar_one_or_none()
            if not site:
                import uuid
                site = Site(id=str(uuid.uuid4()), name=site_name, url=url)
                session.add(site)
                await session.commit()
            site_id = site.id

        strategy_repo = StrategyRepository(session)
        repair_repo = RepairEventRepository(session)
        snapshot_repo = SnapshotRepository(session)

        orchestrator = HealScrapeOrchestrator(
            strategy_repo=strategy_repo,
            repair_repo=repair_repo,
            snapshot_repo=snapshot_repo,
            schema=DEMO_SCHEMA,
            fields=DEMO_FIELDS,
        )

        html, status, code = await transport.fetch(url)

    await transport.close()

    if not html:
        logger.error(f"Failed to fetch {url}: {status} ({code})")
        return

    async with async_session() as session:
        strategy_repo = StrategyRepository(session)
        repair_repo = RepairEventRepository(session)
        snapshot_repo = SnapshotRepository(session)

        orchestrator = HealScrapeOrchestrator(
            strategy_repo=strategy_repo,
            repair_repo=repair_repo,
            snapshot_repo=snapshot_repo,
            schema=DEMO_SCHEMA,
            fields=DEMO_FIELDS,
        )

        result = await orchestrator.run(html, url, site_id)

    logger.info(f"Status: {result.status}, Quality: {result.quality_score:.2f}, Healed: {result.healed}")
    if result.healed_fields:
        logger.info(f"Healed fields: {result.healed_fields}")
    if result.repair_event_id:
        logger.info(f"Repair event: {result.repair_event_id}")

    return result


async def scheduler_loop():
    from app.config import get_settings
    settings = get_settings()

    while True:
        try:
            await run_scrape_job(
                settings.demo_target_url,
                settings.demo_site_name,
            )
        except Exception as e:
            logger.error(f"Scrape job failed: {e}")
        await asyncio.sleep(30)


def start_scheduler():
    asyncio.run(scheduler_loop())


if __name__ == "__main__":
    start_scheduler()
