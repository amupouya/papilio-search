from collections.abc import AsyncIterator
from typing import Unpack

from dishka import Provider, Scope
from elasticsearch import AsyncElasticsearch

from .._engine import Engine
from .._options import ClientOptions


class EngineProvider(Provider):
    """Provide one Elasticsearch engine at application scope."""

    def __init__(
        self,
        source: str | AsyncElasticsearch,
        /,
        *,
        component: str | None = None,
        **client_options: Unpack[ClientOptions],
    ) -> None:
        super().__init__(scope=Scope.APP, component=component)
        self._source = source
        self._client_options = client_options
        self.provide(self._engine)

    async def _engine(self) -> AsyncIterator[Engine]:
        async with Engine(self._source, **self._client_options) as engine:
            yield engine
