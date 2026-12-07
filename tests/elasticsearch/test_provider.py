from asyncio import run
from unittest.mock import patch

import pytest

pytest.importorskip("elasticsearch")
pytest.importorskip("dishka")

from dishka import Provider, Scope, make_async_container  # noqa: E402
from elasticsearch import AsyncElasticsearch  # noqa: E402

from papilio_search import elasticsearch as es  # noqa: E402
from papilio_search.elasticsearch.dishka import EngineProvider  # noqa: E402


class Product(es.Document):
    title: es.M[str]

    class Index:
        name = "products"


class Products(es.Repo[Product]):
    pass


def test_engine_provider_injects_repository_and_closes_owned_client() -> None:
    async def exercise() -> None:
        services = Provider(scope=Scope.APP)
        services.provide(Products)

        with patch.object(AsyncElasticsearch, "close", autospec=True) as close:
            container = make_async_container(
                EngineProvider("http://localhost:9200"), services
            )
            try:
                products = await container.get(Products)
                assert products is await container.get(Products)
                assert products.engine is await container.get(es.Engine)
            finally:
                await container.close()

            close.assert_awaited_once_with(products.engine.native)

    run(exercise())
