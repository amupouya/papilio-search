from asyncio import gather, run
from collections.abc import AsyncIterator
from os import getenv
from typing import NotRequired, assert_type
from uuid import uuid4

import pytest

pytest.importorskip("typesense")

from httpx import AsyncClient  # noqa: E402

from papilio_search import typesense as ts  # noqa: E402
from papilio_search.typesense.exceptions import (  # noqa: E402
    ObjectAlreadyExists,
    ObjectNotFound,
)


class Product(ts.Document, closed=True):
    title: str
    brand: ts.FacetText
    price: int
    stock: ts.Int32
    locations: NotRequired[ts.GeoPoints]


class Products(ts.Repo[Product]):
    collection = f"papilio-products-{uuid4().hex}"


def test_catalog_on_typesense() -> None:
    url = getenv("PAPILIO_TEST_TYPESENSE_URL")
    key = getenv("PAPILIO_TEST_TYPESENSE_API_KEY")
    if url is None or key is None:
        pytest.skip("Set Typesense test connection details for a disposable server.")

    async def exercise(url: str, key: str) -> None:
        async with AsyncClient() as http:
            async with ts.Engine(url, api_key=key, http_client=http) as engine:
                products = Products(engine)
                first, second = await gather(
                    ts.collections.create_missing(engine, Products, locale="fa"),
                    ts.collections.create_missing(engine, Products, locale="fa"),
                )
                assert {first.created, second.created} == {True, False}
                try:
                    document = Product(
                        id="p1",
                        title="کیبورد مکانیکی",
                        brand="آلفا",
                        price=100,
                        stock=3,
                        locations=[[35.69, 51.39], [35.71, 51.42]],
                    )
                    made = assert_type(await products.create(document), Product)
                    assert made.get("id") == "p1"
                    assert made.get("locations") == document.get("locations")
                    with pytest.raises(ObjectAlreadyExists) as conflict:
                        await products.create(document)
                    assert conflict.value.args[0] == 409
                    assert "p1" in str(conflict.value)

                    async def incoming() -> AsyncIterator[dict[str, object]]:
                        yield {
                            "id": "p2",
                            "title": "کیبورد بی‌سیم",
                            "brand": "بتا",
                            "price": 150,
                            "stock": 7,
                        }
                        yield {
                            "id": "bad",
                            "title": "نامعتبر",
                            "brand": "بتا",
                            "price": "x",
                            "stock": 1,
                        }
                        yield {
                            "id": "p1",
                            "title": "تکراری",
                            "brand": "آلفا",
                            "price": 123,
                            "stock": 5,
                        }

                    imported = [
                        item
                        async for item in products.import_many(
                            incoming(),
                            chunk_size=2,
                            dirty_values="reject",
                        )
                    ]
                    assert [
                        (item.position, item.id, item.success, item.code)
                        for item in imported
                    ] == [
                        (0, "p2", True, None),
                        (1, "bad", False, 400),
                        (2, "p1", False, 409),
                    ]

                    page = assert_type(
                        await products.search(
                            q="کیبو",
                            query_by="title",
                            num_typos=0,
                            prefix=True,
                            filter_by="price:<=150",
                            facet_by="brand",
                            sort_by="price:asc",
                        ),
                        ts.SearchResult[Product],
                    )
                    assert [
                        hit["document"]["title"] for hit in page.get("hits", [])
                    ] == [
                        "کیبورد مکانیکی",
                        "کیبورد بی‌سیم",
                    ]
                    facets = page.get("facet_counts", [])
                    assert {
                        item["value"]: item["count"] for item in facets[0]["counts"]
                    } == {
                        "آلفا": 1,
                        "بتا": 1,
                    }
                    with pytest.raises(ValueError, match="field projection"):
                        await products.search(
                            q="کیبو", query_by="title", include_fields="title"
                        )

                    changed = await products.update_by_id("p1", {"stock": 8})
                    assert (
                        changed["stock"] == 8 and changed["title"] == document["title"]
                    )
                    assert (
                        assert_type(await products.get_by_id("p1"), Product) == changed
                    )
                    deleted = await products.delete_by_id("p1")
                    assert deleted.get("id") == "p1"
                    with pytest.raises(ObjectNotFound) as missing:
                        await products.get_by_id("p1")
                    assert missing.value.args[0] == 404

                    created = [
                        item
                        async for item in products.import_many(
                            [Product(title="سند خودکار", brand="بتا", price=5, stock=1)]
                        )
                    ]
                    assert created[0].success and created[0].id is not None
                    assert await products.get_by_id(created[0].id)
                    assert [item async for item in products.import_many([])] == []
                finally:
                    await products.native.delete()
            assert not http.is_closed
            health = await http.get(f"{url}/health")
            assert health.json()["ok"]

    run(exercise(url, key))
