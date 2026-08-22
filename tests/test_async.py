import pytest
import asyncio
from app.core.healing.shadow import shadow_validate
from app.core.quality.contracts import EntitySchema, FieldSchema, FieldType
from app.core.resilience.circuit_breaker import CircuitBreaker, CircuitState


@pytest.mark.asyncio
async def test_shadow_validation_improved():
    html = '<html><body><h1 class="title">New Title</h1><span class="price">$19.99</span></body></html>'
    soup = __import__("bs4").BeautifulSoup(html, "lxml")
    fields = {"title": {"css_selector": ".title"}, "price": {"css_selector": ".price"}}
    schema = EntitySchema(
        entity_type="product",
        fields=[
            FieldSchema(name="title", field_type=FieldType.string),
            FieldSchema(name="price", field_type=FieldType.price),
        ],
    )
    old_data = {"title": None, "price": None}
    result = await shadow_validate(soup, fields, schema, old_data, {"field_name": "title", "css_selector": ".title"}, "css")
    assert result.improved is True
    assert result.new_score > 0


@pytest.mark.asyncio
async def test_shadow_validation_no_improvement():
    html = '<html><body><span class="empty"></span></body></html>'
    soup = __import__("bs4").BeautifulSoup(html, "lxml")
    fields = {"title": {"css_selector": ".nonexistent"}}
    schema = EntitySchema(
        entity_type="product",
        fields=[FieldSchema(name="title", field_type=FieldType.string, nullable=False)],
    )
    result = await shadow_validate(soup, fields, schema, {"title": None}, {"field_name": "title", "css_selector": ".title"}, "css")
    assert result.improved is False


@pytest.mark.asyncio
async def test_circuit_breaker_call_blocks_when_open():
    cb = CircuitBreaker(failure_threshold=1)
    cb.record_failure()
    assert cb.state == CircuitState.OPEN

    async def dummy():
        return "ok"

    with pytest.raises(Exception, match="OPEN"):
        await cb.call(dummy)


@pytest.mark.asyncio
async def test_circuit_breaker_call_succeeds_when_normal():
    cb = CircuitBreaker(failure_threshold=3)
    assert cb.state == CircuitState.NORMAL

    async def dummy():
        return "success"

    result = await cb.call(dummy)
    assert result == "success"
