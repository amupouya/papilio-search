from asyncio import run
from os import getenv
from typing import assert_type
from uuid import uuid4

import pytest

pytest.importorskip("elasticsearch")

from papilio_search import elasticsearch as es  # noqa: E402
from papilio_search.elasticsearch.exceptions import ConflictError, NotFoundError  # noqa: E402


class Product(es.Document):
    title: es.M[str] = es.mapped_field(es.field.Text(analyzer="persian"))
    active: es.M[bool] = es.mapped_field(default=True)
    price: es.M[int] = es.mapped_field(es.field.Long(), default=0)
    label: es.M[str | None] = es.mapped_field(es.field.Keyword(), default=None)

    class Index:
        name = f"papilio-search-test-{uuid4().hex}"
        settings = {"number_of_shards": 1, "number_of_replicas": 0}


class Products(es.Repo[Product]):
    pass


def test_single_document_operations_and_typed_search() -> None:
    url = getenv("PAPILIO_TEST_ELASTICSEARCH_URL")
    if url is None:
        pytest.skip("Set PAPILIO_TEST_ELASTICSEARCH_URL to a disposable server.")

    async def exercise(url: str) -> None:
        async with es.Engine(url) as engine:
            products = Products(engine)
            await Product.init(using=engine.native)
            try:
                assert await products.get_by_id("missing") is None
                document = Product(title="کیبورد", label="عرضه", price=42)
                created = await products.create("p-42", document, refresh=True)
                assert (created.id, created.result) == ("p-42", "created")
                assert (created.version, created.forced_refresh) == (1, True)
                assert created.shards == es.ShardStats(total=1, successful=1, failed=0)
                with pytest.raises(ConflictError) as conflict:
                    await products.create("p-42", document)
                assert conflict.value.status_code == 409
                assert (
                    conflict.value.body["error"]["type"]
                    == "version_conflict_engine_exception"
                )

                page = assert_type(
                    await products.search(
                        es.match(Product.title, "كيبورد"),
                        filters=[es.term(Product.active, True)],
                    ),
                    es.Page[Product],
                )
                assert (page.total, page.total_relation, page.failed_shards) == (
                    1,
                    "eq",
                    0,
                )
                hit = page.hits[0]
                assert (hit.id, hit.document.title) == ("p-42", "کیبورد")
                assert hit.score is not None
                assert hit.index == Product.index_name()
                assert hit.sort is None
                assert page.took_ms is not None and page.took_ms >= 0
                assert page.max_score == hit.score
                assert page.shards == es.ShardStats(1, 1, 0, skipped=0)

                sorted_page = await products.search(sort=[Product.price])
                assert sorted_page.hits[0].sort == [42]
                assert sorted_page.hits[0].score is None
                assert sorted_page.max_score is None

                uncounted = await products.search(track_total_hits=False)
                assert uncounted.total is None
                assert uncounted.total_relation is None

                changed = await products.update_by_id(
                    "p-42", es.set_(Product.active, False), es.set_(Product.label, None)
                )
                assert changed.result == "updated"
                assert changed.version == 2
                noop = await products.update_by_id(
                    "p-42", es.set_(Product.active, False)
                )
                assert (noop.result, noop.version) == ("noop", changed.version)
                assert noop.shards == es.ShardStats(total=0, successful=0, failed=0)
                assert noop.forced_refresh is None
                row = assert_type(await products.get_by_id("p-42"), Product | None)
                assert row is not None and row.title == "کیبورد"
                assert row.active is False
                stored = await engine.native.get(index=Product.index_name(), id="p-42")
                assert stored["_source"]["label"] is None

                replaced = await products.put("p-42", Product(title="موس"))
                assert replaced.result == "updated"
                row = await products.get_by_id("p-42")
                assert row is not None and row.title == "موس"
                assert (await products.delete_by_id("p-42")).result == "deleted"
                missing = await products.delete_by_id("p-42")
                assert missing.result == "not_found"
                assert missing.version is not None
                assert missing.shards == es.ShardStats(total=1, successful=1, failed=0)
            finally:
                await engine.native.indices.delete(index=Product.index_name())

            with pytest.raises(NotFoundError, match="index_not_found_exception"):
                await products.get_by_id("p-42")

    run(exercise(url))


def test_bound_statement_returns_highlights_and_aggregations() -> None:
    url = getenv("PAPILIO_TEST_ELASTICSEARCH_URL")
    if url is None:
        pytest.skip("Set PAPILIO_TEST_ELASTICSEARCH_URL to a disposable server.")

    async def exercise(url: str) -> None:
        async with es.Engine(url) as engine:
            products = Products(engine)
            await Product.init(using=engine.native)
            try:
                await products.create(
                    "low", Product(title="کیبورد مکانیکی", price=10, label="sale")
                )
                await products.create(
                    "high",
                    Product(title="کیبورد مکانیکی", price=50, label="new"),
                    refresh="wait_for",
                )

                clause = es.query.Bool(
                    must=[es.phrase(Product.title, "كيبورد مکانیکی")],
                    filter=[es.range_(Product.price, lte=20)],
                )
                page = await products.search(clause)
                assert [hit.id for hit in page.hits] == ["low"]

                stmt = products.stmt().query(clause).highlight(Product.title)
                stmt.aggs.bucket("labels", es.aggs.Terms(field=Product.label))
                response = await stmt.execute()

                assert assert_type(response.hits[0], Product).meta["id"] == "low"
                assert "<em>" in response.hits[0].meta["highlight"]["title"][0]
                buckets = response.to_dict()["aggregations"]["labels"]["buckets"]
                assert buckets == [{"key": "sale", "doc_count": 1}]
                assert "aggs" not in products.stmt().to_dict()
            finally:
                await engine.native.indices.delete(index=Product.index_name())

    run(exercise(url))
