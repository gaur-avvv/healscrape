import asyncio
import time
import schedule
from app.core.collection.brightdata import BrightDataClient
from app.core.collection.transport import Transport
from app.core.extraction.router import ExtractionRouter
from app.core.quality.scoring import score_extraction
from app.core.quality.contracts import EntitySchema, FieldSchema, FieldType
from app.core.intelligence.fingerprints import compute_fingerprint


async def run_scrape_job(url: str, site_name: str):
    print(f"[Worker] Scraping {url}")
    transport = Transport()
    router = ExtractionRouter()

    html, status, code = await transport.fetch(url)
    await transport.close()

    if not html:
        print(f"[Worker] Failed to fetch {url}: {status} ({code})")
        return

    fields = {
        "name": {"css_selector": "h1"},
        "price": {"css_selector": ".price"},
        "image": {"css_selector": "img"},
    }
    schema = EntitySchema(
        entity_type="product",
        fields=[
            FieldSchema(name="name", field_type=FieldType.string),
            FieldSchema(name="price", field_type=FieldType.price),
            FieldSchema(name="image", field_type=FieldType.url, nullable=True),
        ],
    )

    soup = router.extract_all(__import__("bs4").BeautifulSoup(html, "lxml"), fields)
    data = {k: v.value for k, v in soup.items()}
    quality = score_extraction(data, schema)
    fingerprint = compute_fingerprint(html)

    print(f"[Worker] Extracted: {data}")
    print(f"[Worker] Quality: {quality.score:.2f}")
    print(f"[Worker] Fingerprint: {fingerprint}")


def start_scheduler():
    from app.config import get_settings
    settings = get_settings()
    schedule.every(30).seconds.do(
        lambda: asyncio.run(run_scrape_job(settings.demo_target_url, settings.demo_site_name))
    )

    while True:
        schedule.run_pending()
        time.sleep(1)


if __name__ == "__main__":
    start_scheduler()
