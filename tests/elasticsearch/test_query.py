import pytest

pytest.importorskip("elasticsearch")

from papilio_search import elasticsearch as es  # noqa: E402


def test_query_helpers_build_native_clauses() -> None:
    assert es.phrase("title", "کیبورد مکانیکی").to_dict() == {
        "match_phrase": {"title": {"query": "کیبورد مکانیکی"}}
    }
    assert es.terms("brand", ["a", "b"]).to_dict() == {"terms": {"brand": ["a", "b"]}}
    assert es.range_("price", gte=10, lt=50).to_dict() == {
        "range": {"price": {"gte": 10, "lt": 50}}
    }
    assert es.exists("brand").to_dict() == {"exists": {"field": "brand"}}
    assert es.prefix("sku", "kb-").to_dict() == {"prefix": {"sku": {"value": "kb-"}}}
    with pytest.raises(ValueError, match="both gt and gte"):
        es.range_("price", gt=1, gte=2)
