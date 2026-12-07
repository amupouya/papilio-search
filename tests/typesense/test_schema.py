from __future__ import annotations

from typing import NotRequired

import pytest

pytest.importorskip("typesense")

from papilio_search import typesense as ts  # noqa: E402


class Catalog(ts.Document, closed=True):
    title: str
    brand: ts.FacetText
    sku: ts.InfixText
    display_name: ts.SortText
    price: ts.Int64
    stock: ts.Int32
    stocks: ts.Int32Array
    labels: list[str]
    ratings: ts.FloatArray
    sizes: ts.Int64Array
    flags: ts.BoolArray
    location: ts.GeoPoint
    locations: ts.GeoPoints
    boundary: ts.GeoPolygon
    metadata: ts.Object
    related: ts.ObjectArray
    dynamic: ts.Auto
    keywords: ts.StringOrArray
    photo: ts.Image
    featured: bool
    rating: float
    notes: NotRequired[str]
    color: NotRequired[str | None]


class Catalogs(ts.Repo[Catalog]):
    collection = "catalog"


def test_typesense_field_aliases_and_locale() -> None:
    native = ts.collections.schema(Catalogs, locale="ja", default_sorting_field="price")
    fields = {field.get("name"): field for field in native["fields"]}
    assert native.get("enable_nested_fields") is True
    assert native.get("default_sorting_field") == "price"
    assert "id" not in fields
    assert {name: field.get("type") for name, field in fields.items()} == {
        "title": "string",
        "brand": "string",
        "sku": "string",
        "display_name": "string",
        "price": "int64",
        "stock": "int32",
        "stocks": "int32[]",
        "labels": "string[]",
        "ratings": "float[]",
        "sizes": "int64[]",
        "flags": "bool[]",
        "location": "geopoint",
        "locations": "geopoint[]",
        "boundary": "geopolygon",
        "metadata": "object",
        "related": "object[]",
        "dynamic": "auto",
        "keywords": "string*",
        "photo": "image",
        "featured": "bool",
        "rating": "float",
        "notes": "string",
        "color": "string",
    }
    assert fields["title"].get("locale") == "ja"
    assert fields["brand"].get("facet") is True
    assert fields["sku"].get("infix") is True
    assert fields["display_name"].get("sort") is True
    assert fields["notes"].get("optional") is True
    assert fields["color"].get("optional") is True
    assert fields["price"].get("locale") is None
