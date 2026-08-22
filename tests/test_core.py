import pytest
from bs4 import BeautifulSoup
from app.core.extraction.router import ExtractionRouter
from app.core.quality.scoring import score_extraction
from app.core.quality.contracts import EntitySchema, FieldSchema, FieldType
from app.core.intelligence.fingerprints import compute_fingerprint, compute_drift
from app.core.intelligence.similarity import compute_element_fingerprint, compute_similarity
from app.core.collection.vault import SessionVault
from app.core.healing.pruner import prune_dom_for_llm
from app.core.healing.candidates import generate_candidates
from app.core.healing.detector import classify_failure, FailureType
from app.core.healing.ranker import rank_candidates
from app.core.resilience.circuit_breaker import CircuitBreaker, CircuitState


class TestExtraction:
    def setup_method(self):
        self.router = ExtractionRouter()
        self.html = """<html><body>
        <h1 class="title">Test Product</h1>
        <span class="price">$49.99</span>
        <script type="application/ld+json">{"name": "JSONLD Product", "price": 29.99}</script>
        </body></html>"""
        self.soup = BeautifulSoup(self.html, "lxml")

    def test_css_extraction(self):
        result = self.router.extract_field(self.soup, "title", {"css_selector": ".title"})
        assert result is not None
        assert result.value == "Test Product"
        assert result.strategy == "css"

    def test_jsonld_extraction(self):
        result = self.router.extract_field(self.soup, "name", {})
        assert result is not None
        assert result.strategy == "jsonld"

    def test_extraction_all(self):
        fields = {"title": {"css_selector": ".title"}, "price": {"css_selector": ".price"}}
        results = self.router.extract_all(self.soup, fields)
        assert "title" in results
        assert "price" in results

    def test_extraction_fallback(self):
        result = self.router.extract_field(self.soup, "missing", {"css_selector": ".nonexistent"})
        assert result is None


class TestQuality:
    def test_valid_extraction(self):
        schema = EntitySchema(
            entity_type="product",
            fields=[
                FieldSchema(name="name", field_type=FieldType.string),
                FieldSchema(name="price", field_type=FieldType.price),
            ],
        )
        data = {"name": "Widget", "price": "$19.99"}
        result = score_extraction(data, schema)
        assert result.valid
        assert result.score > 0.8

    def test_invalid_extraction(self):
        schema = EntitySchema(
            entity_type="product",
            fields=[
                FieldSchema(name="name", field_type=FieldType.string, nullable=False),
            ],
        )
        data = {"name": None}
        result = score_extraction(data, schema)
        assert not result.valid


class TestFingerprints:
    def test_same_html_same_fingerprint(self):
        fp1 = compute_fingerprint("<html><body><p>test</p></body></html>")
        fp2 = compute_fingerprint("<html><body><p>test</p></body></html>")
        assert fp1 == fp2

    def test_different_html_different_fingerprint(self):
        fp1 = compute_fingerprint("<html><body><p>test</p></body></html>")
        fp2 = compute_fingerprint("<html><body><div>different</div></body></html>")
        assert fp1 != fp2

    def test_drift_calculation(self):
        drift = compute_drift("abc123", "abc456")
        assert 0.0 < drift < 1.0


class TestVault:
    def test_default_profiles(self):
        vault = SessionVault()
        session = vault.get_session()
        assert "user_agent" in session
        assert "headers" in session

    def test_rotation(self):
        vault = SessionVault()
        s1 = vault.get_session()
        vault.rotate()
        s2 = vault.get_session()
        assert s1 != s2 or vault._current_index > 0

    def test_returns_dict(self):
        vault = SessionVault()
        session = vault.get_session()
        assert isinstance(session, dict)


class TestPruner:
    def test_prunes_scripts(self):
        html = '<html><body><script>alert(1)</script><p>Price: $19.99</p></body></html>'
        result = prune_dom_for_llm(html, "price")
        assert "<script>" not in result
        assert "$19.99" in result

    def test_prunes_styles(self):
        html = '<html><head><style>body{color:red}</style></head><body><p>$19.99</p></body></html>'
        result = prune_dom_for_llm(html, "price")
        assert "<style>" not in result

    def test_respects_max_length(self):
        html = "<html><body>" + "<p>$19.99</p>" * 100 + "</body></html>"
        result = prune_dom_for_llm(html, "price", max_length=100)
        assert len(result) <= 150


class TestSimilarity:
    def test_identical_fingerprints(self):
        html = '<div><span class="price">$19.99</span></div>'
        soup = BeautifulSoup(html, "lxml")
        el = soup.find("span")
        fp1 = compute_element_fingerprint(el)
        fp2 = compute_element_fingerprint(el)
        sim = compute_similarity(fp1, fp2)
        assert sim >= 0.8

    def test_different_fingerprints(self):
        html = '<div><span class="price">$19.99</span></div>'
        soup = BeautifulSoup(html, "lxml")
        el1 = soup.find("span")
        el2 = soup.find("div")
        fp1 = compute_element_fingerprint(el1)
        fp2 = compute_element_fingerprint(el2)
        sim = compute_similarity(fp1, fp2)
        assert sim < 0.8


class TestCandidates:
    def test_generates_fallbacks(self):
        candidates = generate_candidates("price", "css", None, [])
        assert len(candidates) > 0
        assert any(c.strategy_type == "xpath" for c in candidates)

    def test_ranking(self):
        candidates = generate_candidates("price", "css", None, [])
        ranked = rank_candidates(candidates)
        assert len(ranked) == len(candidates)

    def test_fingerprint_candidates(self):
        html = '<div><span class="price">$19.99</span></div>'
        soup = BeautifulSoup(html, "lxml")
        el = soup.find("span")
        fp = compute_element_fingerprint(el)
        candidates = generate_candidates("price", "css", None, [], reference_fingerprint=fp, candidate_elements=[str(el)])
        assert len(candidates) > 0


class TestDetector:
    def test_empty_result(self):
        failure = classify_failure("price", None, "$19.99", 0.5)
        assert failure.failure_type == FailureType.empty_result

    def test_quality_drop(self):
        failure = classify_failure("price", "$abc", "$19.99", 0.2)
        assert failure.failure_type == FailureType.quality_drop

    def test_no_failure(self):
        failure = classify_failure("price", "$19.99", "$19.99", 0.9)
        assert failure.drift_score == 0.0


class TestCircuitBreaker:
    def test_normal_state(self):
        cb = CircuitBreaker(failure_threshold=3)
        assert cb.state == CircuitState.NORMAL

    def test_opens_after_threshold(self):
        cb = CircuitBreaker(failure_threshold=3)
        for _ in range(3):
            cb.record_failure()
        assert cb.state == CircuitState.OPEN

    def test_half_open_after_timeout(self):
        cb = CircuitBreaker(failure_threshold=1, recovery_timeout=0.01)
        cb.record_failure()
        assert cb.state == CircuitState.OPEN
        import time
        time.sleep(0.02)
        assert cb.state == CircuitState.HALF_OPEN

    def test_success_resets(self):
        cb = CircuitBreaker(failure_threshold=1, recovery_timeout=0.01)
        cb.record_failure()
        import time
        time.sleep(0.02)
        assert cb.state == CircuitState.HALF_OPEN
        cb.record_success()
        cb.record_success()
        assert cb.state == CircuitState.NORMAL
