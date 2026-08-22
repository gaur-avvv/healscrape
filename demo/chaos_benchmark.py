import asyncio
import random
import string
from bs4 import BeautifulSoup
from app.core.extraction.router import ExtractionRouter
from app.core.quality.scoring import score_extraction
from app.core.quality.contracts import EntitySchema, FieldSchema, FieldType
from app.core.intelligence.fingerprints import compute_fingerprint
from app.core.intelligence.drift import calculate_drift
from app.core.healing.detector import classify_failure, FailureType
from app.core.healing.candidates import generate_candidates
from app.core.healing.ranker import rank_candidates
from app.core.healing.shadow import shadow_validate


MUTATION_TYPES = [
    "class_rename",
    "id_rename",
    "tag_change",
    "attribute_change",
    "wrapper_add",
    "text_format",
    "order_change",
    "attribute_remove",
]


def mutate_html(html: str, mutation_type: str) -> tuple[str, str]:
    soup = BeautifulSoup(html, "lxml")
    mutated_element = ""

    if mutation_type == "class_rename":
        elements = soup.find_all(class_=True)
        if elements:
            el = random.choice(elements)
            old_class = el.get("class", [])
            if old_class:
                new_class = [c + "-mut" for c in old_class]
                el["class"] = new_class
                mutated_element = str(el)[:200]

    elif mutation_type == "id_rename":
        elements = soup.find_all(id=True)
        if elements:
            el = random.choice(elements)
            old_id = el.get("id", "")
            el["id"] = old_id + "-mut"
            mutated_element = str(el)[:200]

    elif mutation_type == "tag_change":
        elements = soup.find_all(True)
        if elements:
            el = random.choice(elements)
            el.name = "div" if el.name != "div" else "span"
            mutated_element = str(el)[:200]

    elif mutation_type == "attribute_change":
        elements = soup.find_all(True)
        if elements:
            el = random.choice(elements)
            el["data-mutated"] = "true"
            mutated_element = str(el)[:200]

    elif mutation_type == "wrapper_add":
        elements = soup.find_all(True)
        if elements:
            el = random.choice(elements)
            new_div = soup.new_tag("div")
            new_div["class"] = "wrapper-mut"
            el.wrap(new_div)
            mutated_element = str(new_div)[:200]

    elif mutation_type == "text_format":
        elements = soup.find_all(string=True)
        if elements:
            el = random.choice(elements)
            el.replace_with(el.upper())
            mutated_element = str(el)[:200]

    elif mutation_type == "order_change":
        container = soup.find("body") or soup.find("div")
        if container:
            children = list(container.children)
            if len(children) > 2:
                random.shuffle(children)
                for child in children:
                    container.append(child)
                mutated_element = "order changed"

    elif mutation_type == "attribute_remove":
        elements = soup.find_all(True)
        if elements:
            el = random.choice(elements)
            if el.attrs:
                key = random.choice(list(el.attrs.keys()))
                del el[key]
                mutated_element = str(el)[:200]

    return str(soup), mutated_element


async def run_chaos_benchmark(html: str, fields: dict, schema: EntitySchema, iterations: int = 50) -> dict:
    router = ExtractionRouter()
    recovered = 0
    total = 0
    results = []

    for i in range(iterations):
        mutation_type = random.choice(MUTATION_TYPES)
        mutated_html, mutated_element = mutate_html(html, mutation_type)
        soup = BeautifulSoup(mutated_html, "lxml")

        old_fingerprint = compute_fingerprint(html)
        new_fingerprint = compute_fingerprint(mutated_html)
        drift = calculate_drift("page", old_fingerprint, new_fingerprint)

        extraction = router.extract_all(soup, fields)
        data = {k: v.value for k, v in extraction.items()}
        quality = score_extraction(data, schema)

        total += 1
        if quality.valid:
            recovered += 1
            results.append({"mutation": mutation_type, "recovered": True, "quality": quality.score})
        else:
            candidates = generate_candidates("price", "css", mutated_element, [])
            ranked = rank_candidates(candidates)
            if ranked:
                best = ranked[0]
                shadow = await shadow_validate(soup, fields, schema, data, {"field_name": "price", **best.config}, best.strategy_type)
                if shadow.improved:
                    recovered += 1
                    results.append({"mutation": mutation_type, "recovered": True, "healed": True, "quality": shadow.new_score})
                else:
                    results.append({"mutation": mutation_type, "recovered": False, "quality": quality.score})
            else:
                results.append({"mutation": mutation_type, "recovered": False, "quality": quality.score})

    recovery_rate = recovered / total if total > 0 else 0.0
    return {
        "total_mutations": total,
        "recovered": recovered,
        "recovery_rate": round(recovery_rate, 3),
        "results": results,
    }


if __name__ == "__main__":
    sample_html = """
    <html><body>
    <h1 class="product-title">Demo Product</h1>
    <span class="price">$29.99</span>
    <img class="product-image" src="https://example.com/img.jpg" />
    <div class="description">A great product description here.</div>
    </body></html>
    """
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
    result = asyncio.run(run_chaos_benchmark(sample_html, fields, schema, iterations=20))
    print(f"Recovery rate: {result['recovery_rate']:.1%}")
    print(f"Recovered: {result['recovered']}/{result['total_mutations']}")
