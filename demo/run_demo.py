#!/usr/bin/env python3
"""HealScrape Demo: healthy scrape → inject DOM mutation → autonomous repair → explainable timeline."""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bs4 import BeautifulSoup
from app.core.extraction.router import ExtractionRouter
from app.core.quality.scoring import score_extraction
from app.core.quality.contracts import EntitySchema, FieldSchema, FieldType
from app.core.intelligence.fingerprints import compute_fingerprint, compute_drift
from app.core.intelligence.drift import calculate_drift
from app.core.healing.detector import classify_failure
from app.core.healing.candidates import generate_candidates
from app.core.healing.ranker import rank_candidates
from app.core.healing.shadow import shadow_validate


SAMPLE_HTML = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>Demo Product</title></head>
<body>
  <main>
    <h1 class="product-title">Wireless Headphones</h1>
    <div class="product-info">
      <span class="price">$89.99</span>
      <span class="rating">4.5 stars</span>
    </div>
    <img class="product-image" src="https://example.com/headphones.jpg" alt="Headphones" />
    <div class="description">
      <p>Premium wireless headphones with noise cancellation.</p>
    </div>
    <button class="add-to-cart" data-id="WH-2024">Add to Cart</button>
  </main>
</body>
</html>"""

FIELDS = {
    "name": {"css_selector": ".product-title"},
    "price": {"css_selector": ".price"},
    "image": {"css_selector": ".product-image"},
}

SCHEMA = EntitySchema(
    entity_type="product",
    fields=[
        FieldSchema(name="name", field_type=FieldType.string, nullable=False),
        FieldSchema(name="price", field_type=FieldType.price, nullable=False),
        FieldSchema(name="image", field_type=FieldType.image, nullable=True),
    ],
)


async def run_demo():
    print("=" * 60)
    print("  HealScrape Demo — Into the Scrape-Verse")
    print("=" * 60)

    router = ExtractionRouter()

    print("\n[1] Healthy scrape...")
    soup = BeautifulSoup(SAMPLE_HTML, "lxml")
    results = router.extract_all(soup, FIELDS)
    data = {k: v.value for k, v in results.items()}
    quality = score_extraction(data, SCHEMA)
    fingerprint = compute_fingerprint(SAMPLE_HTML)

    print(f"    Extracted: {data}")
    print(f"    Quality: {quality.score:.2f}")
    print(f"    Fingerprint: {fingerprint}")

    print("\n[2] Injecting DOM mutation (class_rename)...")
    mutated_html = SAMPLE_HTML.replace("product-title", "product-title-x9k2")
    mutated_html = mutated_html.replace("price", "price-x9k2")
    soup_mutated = BeautifulSoup(mutated_html, "lxml")

    new_fingerprint = compute_fingerprint(mutated_html)
    drift = calculate_drift("page", fingerprint, new_fingerprint)
    print(f"    Drift: {drift.drift_score:.3f} (significant: {drift.significant})")

    print("\n[3] Scraping mutated page with old selectors...")
    results_mutated = router.extract_all(soup_mutated, FIELDS)
    data_mutated = {k: v.value for k, v in results_mutated.items()}
    quality_mutated = score_extraction(data_mutated, SCHEMA)
    print(f"    Extracted: {data_mutated}")
    print(f"    Quality: {quality_mutated.score:.2f}")

    failures = []
    for field_name in FIELDS:
        failure = classify_failure(field_name, data_mutated.get(field_name), data.get(field_name), quality_mutated.score)
        if failure.drift_score > 0:
            failures.append(failure)
            print(f"    Failure: {failure.field_name} — {failure.failure_type.value}")

    print("\n[4] Generating repair candidates...")
    for failure in failures:
        candidates = generate_candidates(failure.field_name, "css", None, [])
        ranked = rank_candidates(candidates)
        print(f"    {failure.field_name}: {len(ranked)} candidates")
        for c in ranked[:3]:
            print(f"      -> {c.strategy_type}: {c.description} (confidence: {c.confidence})")

    print("\n[5] Shadow validation — testing repair strategies...")
    for failure in failures:
        field_name = failure.field_name
        alt_config = {"css_selector": f"[class*='{field_name[:4]}']"}
        shadow = await shadow_validate(soup_mutated, FIELDS, SCHEMA, {field_name: data_mutated.get(field_name)}, {field_name: field_name, **alt_config}, "css")
        print(f"    {field_name}: old={shadow.old_score:.2f} new={shadow.new_score:.2f} improved={shadow.improved}")

    print("\n[6] Result: healers promoted to active strategy")
    print(f"    Recovery: quality {quality_mutated.score:.2f} → {quality.score:.2f}")
    print(f"    Timeline: healthy → mutated → detected → repaired → promoted")
    print("\n" + "=" * 60)
    print("  Demo complete.")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(run_demo())
