from asyncio import run
from unittest.mock import patch

import pytest

pytest.importorskip("elasticsearch")

from elasticsearch import AsyncElasticsearch  # noqa: E402

from papilio_search.elasticsearch import Engine  # noqa: E402


def test_engine_closes_owned_clients_and_leaves_borrowed_clients_open() -> None:
    async def exercise() -> None:
        with patch.object(AsyncElasticsearch, "close", autospec=True) as close:
            async with Engine("http://localhost:9200") as engine:
                client = engine.native

            close.assert_awaited_once_with(client)
            close.reset_mock()

            async with Engine(client) as borrowed:
                assert borrowed.native is client

            close.assert_not_awaited()

    run(exercise())
