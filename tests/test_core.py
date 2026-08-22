import pytest
from bs4 import BeautifulSoup
from app.core.extraction.router import ExtractionRouter
from app.core.quality.scoring import score_extraction
from app.core.quality.contracts import EntitySchema, FieldSchema, FieldType
from app.core.intelligence.fingerprints import compute_fingerprint, compute_drift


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
        assert result.value == "JSONLD Product"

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
        fp2 = compute_fingerprint("<html><body><p>different</p></body></html>")
        assert fp1 != fp2

    def test_drift_calculation(self):
        drift = compute_drift("abc123", "abc456")
        assert 0.0 < drift < 1.0
