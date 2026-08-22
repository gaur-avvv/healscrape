import asyncio
import logging
import uuid
from datetime import datetime

import sys
sys.path.insert(0, "/app")

from app.config import get_settings
from app.database import async_session
from app.database.models import Site, StrategyTypeEnum
from app.repositories import StrategyRepository, RepairEventRepository, SnapshotRepository
from app.core.collection.transport import StealthTransport
from app.core.orchestrator import HealScrapeOrchestrator
from app.core.quality.contracts import EntitySchema, FieldSchema, FieldType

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
    "name": {"css_selector": "h1, .product_title, .product-name"},
    "price": {"css_selector": ".price, .product-price, [data-price]"},
    "image": {"css_selector": "img.product-image, .product img"},
}


async def scrape_and_store(url: str, site_name: str):
    transport = StealthTransport()
    try:
        html, status, code = await transport.fetch(url)
        if not html:
            logger.warning(f"Failed to fetch {url}: status={status}")
            return None

        async with async_session() as session:
            from sqlalchemy import select
            result = await session.execute(select(Site).where(Site.name == site_name))
            site = result.scalar_one_or_none()
            if not site:
                site = Site(id=str(uuid.uuid4()), name=site_name, url=url)
                session.add(site)
                await session.commit()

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

            orch_result = await orchestrator.run(html, url, site.id)
            logger.info(f"Scraped {url}: quality={orch_result.quality_score:.2f}, healed={orch_result.healed}")
            return orch_result

    except Exception as e:
        logger.error(f"Scrape failed for {url}: {e}")
        return None
    finally:
        await transport.close()


async def worker_main():
    settings = get_settings()
    urls = [
        (settings.demo_target_url, settings.demo_site_name),
        ("https://quotes.toscrape.com/", "quotes-toscrape"),
        ("https://books.toscrape.com/catalogue/page-2.html", "books-toscrape-demo"),
    ]

    logger.info("Worker starting direct scrape mode")
    for url, name in urls:
        result = await scrape_and_store(url, name)
        if result:
            logger.info(f"Stored snapshot for {name}")
        await asyncio.sleep(2)

    logger.info("Worker scrape cycle complete. Waiting 60s before next cycle...")
    await asyncio.sleep(60)
    await worker_main()


def start_scheduler():
    asyncio.run(worker_main())


if __name__ == "__main__":
    start_scheduler()
