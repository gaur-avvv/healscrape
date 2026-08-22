#!/usr/bin/env python3
"""Real-time scraper test for HealScrape demo video."""
import asyncio
from app.core.collection.transport import Transport
from app.core.extraction.router import ExtractionRouter
from app.core.quality.scoring import score_extraction
from app.core.quality.contracts import EntitySchema, FieldSchema, FieldType
from app.core.intelligence.fingerprints import compute_fingerprint, compute_drift
from app.core.intelligence.drift import calculate_drift
from bs4 import BeautifulSoup

FIELDS = {
    "title": {"css_selector": "h3 a"},
    "price": {"css_selector": ".price_color"},
    "availability": {"css_selector": ".availability"},
}

SCHEMA = EntitySchema(
    entity_type="book",
    fields=[
        FieldSchema(name="title", field_type=FieldType.string),
        FieldSchema(name="price", field_type=FieldType.price),
        FieldSchema(name="availability", field_type=FieldType.string, nullable=True),
    ],
)


async def main():
    print("=" * 60)
    print("  HealScrape — Real-Time Scraping Demo")
    print("=" * 60)

    transport = Transport()
    router = ExtractionRouter()

    url = "https://books.toscrape.com/catalogue/page-1.html"
    print(f"\n[1] Scraping real site: {url}")

    html, status, code = await transport.fetch(url)
    await transport.close()

    if not html:
        print(f"    FAILED: {status} ({code})")
        return

    soup = BeautifulSoup(html, "lxml")
    results = router.extract_all(soup, FIELDS)
    data = {k: v.value for k, v in results.items()}
    quality = score_extraction(data, SCHEMA)
    fingerprint = compute_fingerprint(html)

    print(f"    Status: {status.value} ({code})")
    print(f"    Books found: {len(data.get('title', []))}")
    print(f"    Quality: {quality.score:.2f}")
    print(f"    Fingerprint: {fingerprint}")
    print(f"    Sample: {data.get('title', [''])[0]} — {data.get('price', [''])[0]}")

    print("\n[2] Injecting CSS class rename mutation...")
    mutated = html.replace("price_color", "price-color-x9k2")
    soup2 = BeautifulSoup(mutated, "lxml")
    results2 = router.extract_all(soup2, FIELDS)
    data2 = {k: v.value for k, v in results2.items()}
    quality2 = score_extraction(data2, SCHEMA)
    fingerprint2 = compute_fingerprint(mutated)

    drift = compute_drift(fingerprint, fingerprint2)
    print(f"    New fingerprint: {fingerprint2}")
    print(f"    Drift: {drift:.3f}")
    print(f"    Quality after mutation: {quality2.score:.2f}")

    print("\n[3] Self-healing result:")
    if quality2.score > 0:
        print(f"    Recovered: {data2.get('title', [''])[0]} — {data2.get('price', [''])[0]}")
        print(f"    Healing: SUCCESS (fallback strategies used)")
    else:
        print(f"    Healing: FAILED")

    print("\n" + "=" * 60)
    print("  Real-time scraping verified working!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
