from asyncio import run
from unittest.mock import patch

import pytest

pytest.importorskip("typesense")
pytest.importorskip("dishka")

from dishka import Provider, Scope, make_async_container  # noqa: E402
from httpx import AsyncClient  # noqa: E402
from typesense import AsyncClient as NativeClient  # noqa: E402

from papilio_search import typesense as ts  # noqa: E402
from papilio_search.typesense.dishka import EngineProvider  # noqa: E402


class Product(ts.Document, closed=True):
    title: str


class Products(ts.Repo[Product]):
    collection = "products"


def test_owned_engine_closes_client() -> None:
    async def exercise() -> None:
        engine = ts.Engine("http://localhost:8108", api_key="test-key")
        api = engine.native.api_call
        with patch.object(api, "aclose", wraps=api.aclose) as close:
            async with engine:
                assert engine.native.api_call is api
            close.assert_awaited_once()

    run(exercise())


def test_dishka_borrows_supplied_client() -> None:
    async def exercise() -> None:
        async with AsyncClient() as http:
            native = NativeClient(
                {"nodes": ["http://localhost:8108"], "api_key": "test-key"},
                http_client=http,
            )
            app = Provider(scope=Scope.APP)
            app.provide(Products)
            container = make_async_container(EngineProvider(native), app)
            try:
                products = await container.get(Products)
                assert products is await container.get(Products)
                assert products.engine.native is native
            finally:
                await container.close()
            assert not http.is_closed

    run(exercise())
