from asyncio import run
from collections.abc import AsyncIterator
from os import getenv
from typing import assert_type
from uuid import uuid4

import pytest

pytest.importorskip("elasticsearch")

from elasticsearch import ConflictError, NotFoundError  # noqa: E402

from papilio_search import elasticsearch as es  # noqa: E402


class Product(es.Document):
    title: es.M[str] = es.mapped_field(es.field.Keyword())
    price: es.M[int] = es.mapped_field(es.field.Byte())

    class Index:
        name = f"papilio-bulk-{uuid4().hex}"
        settings = {"number_of_shards": 1, "number_of_replicas": 0}


class Products(es.Repo[Product]):
    pass


def test_bulk_operations_and_errors() -> None:
    url = getenv("PAPILIO_TEST_ELASTICSEARCH_URL")
    if url is None:
        pytest.skip("Set PAPILIO_TEST_ELASTICSEARCH_URL to a disposable server.")

    async def exercise(url: str) -> None:
        async with es.Engine(url) as engine:
            products = Products(engine)
            await es.indices.create_missing(engine, Product)
            try:
                first = Product(title="first", price=10)
                second = Product(title="second", price=20)
                original = await products.create("one", first, refresh=True)

                invalid = Product(title="invalid", price=200)
                results = [
                    item
                    async for item in products.create_many(
                        [
                            es.Write("one", first),
                            es.Write("two", second),
                            es.Write("bad", invalid),
                        ],
                        refresh=True,
                    )
                ]
                assert [(item.id, item.status) for item in results] == [
                    ("one", 409),
                    ("two", 201),
                    ("bad", 400),
                ]
                assert results[0].error is not None
                assert results[0].error.code == "version_conflict_engine_exception"
                assert results[1].result is not None
                assert results[1].result.result == "created"
                assert results[2].error is not None and results[2].error.reason

                rows = assert_type(
                    await products.get_by_ids(["two", "missing", "one", "two"]),
                    tuple[es.ReadItem[Product], ...],
                )
                assert [item.id for item in rows] == ["two", "missing", "one", "two"]
                assert [item.document is not None for item in rows] == [
                    True,
                    False,
                    True,
                    True,
                ]
                assert await products.get_by_ids([]) == ()

                changed = [
                    item
                    async for item in products.update_by_ids(
                        ["one", "two"],
                        es.set_(Product.price, 11),
                        refresh=True,
                        chunk_size=1,
                    )
                ]
                assert all(
                    item.result and item.result.result == "updated" for item in changed
                )
                with pytest.raises(ConflictError) as conflict:
                    await products.put(
                        "one",
                        first,
                        if_seq_no=original.seq_no,
                        if_primary_term=original.primary_term,
                    )
                assert es.error(conflict.value).status == 409

                patches = [es.Patch("one", (es.set_(Product.price, 12),))]
                updated = [item async for item in products.update_many(patches)]
                assert updated[0].result and updated[0].result.result == "updated"

                upserts = [es.Upsert("new", first, (es.set_(Product.price, 13),))]
                inserted = [
                    item async for item in products.upsert_many(upserts, refresh=True)
                ]
                assert inserted[0].result and inserted[0].result.result == "created"
                new = await products.get_by_id("new")
                assert new is not None and new.price == 10
                upserted = await products.upsert_by_id(
                    "new", second, es.set_(Product.price, 13), refresh=True
                )
                assert upserted.result == "updated"
                new = await products.get_by_id("new")
                assert new is not None and new.price == 13 and new.title == "first"

                async def writes() -> AsyncIterator[es.Write[Product]]:
                    yield es.Write("new", second)

                puts = [item async for item in products.put_many(writes())]
                assert puts[0].result and puts[0].result.result == "updated"
                deleted = [
                    item async for item in products.delete_by_ids(["new", "missing"])
                ]
                assert deleted[0].result and deleted[0].result.result == "deleted"
                assert deleted[1].result and deleted[1].result.result == "not_found"
                assert deleted[1].error is None and deleted[1].status == 404

            finally:
                await engine.native.indices.delete(index=Product.index_name())

            absent = await products.get_by_ids(["one"])
            assert absent[0].error is not None
            assert absent[0].error.code == "index_not_found_exception"
            with pytest.raises(NotFoundError):
                await products.get_by_id("one")

    run(exercise(url))
