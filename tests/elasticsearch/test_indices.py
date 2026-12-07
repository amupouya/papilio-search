import sys
from asyncio import CancelledError, Event, create_task, gather, run, timeout
from importlib import import_module
from os import getenv
from pathlib import Path
from typing import assert_type
from uuid import uuid4

import pytest

pytest.importorskip("elasticsearch")

from papilio_search import elasticsearch as es  # noqa: E402


class Product(es.Document):
    price: es.M[int] = es.mapped_field(es.field.Long())
    offers: es.M[list[dict[str, object]]] = es.mapped_field(
        es.field.Nested(properties={"seller": es.field.Keyword()}),
        default_factory=list,
    )

    class Index:
        name = f"papilio-index-{uuid4().hex}"
        settings = {"number_of_replicas": 0}


class Extended(es.Document):
    price: es.M[int] = es.mapped_field(es.field.Long())
    label: es.M[str] = es.mapped_field(es.field.Keyword())
    offers: es.M[list[dict[str, object]]] = es.mapped_field(
        es.field.Nested(
            properties={"seller": es.field.Keyword(), "stock": es.field.Long()}
        ),
        default_factory=list,
    )

    class Index:
        name = f"papilio-extended-{uuid4().hex}"


class Incompatible(es.Document):
    price: es.M[str] = es.mapped_field(es.field.Keyword())

    class Index:
        name = f"papilio-incompatible-{uuid4().hex}"


class Concurrent(es.Document):
    class Index:
        name = f"papilio-concurrent-{uuid4().hex}"


class Products(es.Repo[Product]):
    pass


class Interrupted(Exception):
    pass


def test_mapping_plan_reindex_alias_and_pit() -> None:
    url = getenv("PAPILIO_TEST_ELASTICSEARCH_URL")
    if url is None:
        pytest.skip("Set PAPILIO_TEST_ELASTICSEARCH_URL to a disposable server.")

    async def exercise(url: str) -> None:
        async with es.Engine(url) as engine:
            products = Products(engine)
            alias = Product.index_name()
            first = f"{alias}-v1"
            second = f"{alias}-v2"
            client = engine.native
            assert (
                await es.indices.plan(engine, Product, name=first)
            ).status == "missing"
            try:
                raced = Concurrent.index_name()
                results = await gather(
                    es.indices.create_missing(engine, Concurrent),
                    es.indices.create_missing(engine, Concurrent),
                )
                assert sum(result.created == (raced,) for result in results) == 1
                assert sum(result.existing == (raced,) for result in results) == 1
                await es.indices.create(engine, Product, name=first)
                alias_filter = {"range": {"price": {"gte": 0}}}
                await client.indices.put_alias(
                    index=first,
                    name=alias,
                    is_write_index=True,
                    filter=alias_filter,
                )
                first_result, second_result = await gather(
                    es.indices.create_missing(engine, Product),
                    es.indices.create_missing(engine, Product),
                )
                assert first_result.existing == second_result.existing == (alias,)
                with pytest.raises(ValueError, match="More than one declaration"):
                    await es.indices.create_missing(engine, Product, Product)

                change = await es.indices.plan(engine, Extended, name=alias)
                assert (change.index, change.status) == (first, "additive")
                assert change.additions == {
                    "properties": {
                        "label": {"type": "keyword"},
                        "offers": {
                            "type": "nested",
                            "properties": {"stock": {"type": "long"}},
                        },
                    },
                }
                await es.indices.apply(engine, change)
                assert (
                    await es.indices.plan(engine, Extended, name=alias)
                ).status == "unchanged"
                conflict = await es.indices.plan(engine, Incompatible, name=alias)
                assert conflict.status == "reindex"
                assert conflict.differences == ("properties.price.type",)
                with pytest.raises(ValueError, match="reindex"):
                    await es.indices.apply(engine, conflict)

                for id, price in (("x", 10), ("y", 10), ("z", 20)):
                    await products.create(id, Product(price=price), refresh=True)

                assert await products.count() == 3
                stmt = products.stmt().sort(Product.price)
                response = await stmt.execute()
                assert all(isinstance(hit, Product) for hit in response.hits)
                page = await products.search()
                assert all(isinstance(hit.document, Product) for hit in page.hits)
                assert all(hit.index == first for hit in page.hits)

                async with products.iterate(stmt, size=1) as hits:
                    collected = [
                        assert_type(hit, es.Hit[Product]) async for hit in hits
                    ]
                assert {hit.id for hit in collected} == {"x", "y", "z"}
                assert len(collected) == 3

                truncated = products.stmt().sort(Product.price).extra(terminate_after=1)
                with pytest.raises(RuntimeError, match="incomplete results"):
                    async with products.iterate(truncated, size=2) as hits:
                        await anext(hits)

                with pytest.raises(Interrupted):
                    async with products.iterate(size=1) as hits:
                        await anext(hits)
                        raise Interrupted
                async with products.iterate(size=1) as hits:
                    async for _ in hits:
                        break

                ready = Event()

                async def consume() -> None:
                    async with products.iterate(size=1) as hits:
                        await anext(hits)
                        ready.set()
                        await Event().wait()

                task = create_task(consume())
                async with timeout(10):
                    await ready.wait()
                task.cancel()
                with pytest.raises(CancelledError):
                    await task
                stats = await client.indices.stats(index=first, metric="search")
                assert stats["indices"][first]["total"]["search"]["open_contexts"] == 0

                changed = await products.update_by_query(
                    es.term(Product.price, 20),
                    es.set_(Product.price, 30),
                    refresh=True,
                )
                assert changed.updated == 1 and not changed.failures
                rejected = await products.update_by_query(
                    es.term(Product.price, 30),
                    es.set_(Product.price, "invalid"),
                )
                assert rejected.status == 400
                assert rejected.failures[0].code == "document_parsing_exception"
                deleted = await products.delete_by_query(
                    es.term(Product.price, 30),
                    refresh=True,
                )
                assert deleted.deleted == 1 and not deleted.failures

                await es.indices.create(engine, Extended, name=second)
                copied = await es.indices.reindex(engine, first, second, refresh=True)
                assert copied.created == 2 and not copied.failures
                rerun = await es.indices.reindex(engine, first, second)
                assert rerun.status == 409 and rerun.version_conflicts == 2
                await es.indices.switch_alias(engine, alias, first, second)
                alias_settings = await client.indices.get_alias(name=alias)
                assert (
                    alias_settings[second]["aliases"][alias]["filter"] == alias_filter
                )
                assert await products.count() == 2
                assert (await products.put("v2", Product(price=70))).index == second
            finally:
                await client.indices.delete(
                    index=[first, second, Concurrent.index_name()],
                    ignore_unavailable=True,
                )

    run(exercise(url))


def test_discovery_uses_named_modules(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pytest.importorskip("papilio_tools")
    package = tmp_path / "search_discovery_example"
    package.mkdir()
    (package / "__init__.py").write_text("")
    (package / "documents.py").write_text(
        "from papilio_search.elasticsearch import Document\n"
        "class Book(Document):\n"
        "    class Index:\n"
        "        name = 'books'\n"
    )
    (package / "unrelated.py").write_text(
        "raise AssertionError('not a document module')\n"
    )
    monkeypatch.setattr(sys, "path", [str(tmp_path), *sys.path])
    discovered = es.indices.discover(import_module("search_discovery_example"))
    assert [document.index_name() for document in discovered] == ["books"]
