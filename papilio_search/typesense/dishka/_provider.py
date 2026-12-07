from collections.abc import AsyncIterator

from dishka import Provider, Scope
from httpx import AsyncClient as HTTPClient

from .._engine import Engine, EngineSource


class EngineProvider(Provider):
    """Provide one Typesense engine at application scope."""

    def __init__(
        self,
        source: EngineSource,
        /,
        *,
        api_key: str | None = None,
        http_client: HTTPClient | None = None,
        component: str | None = None,
    ) -> None:
        super().__init__(scope=Scope.APP, component=component)
        self._source = source
        self._api_key = api_key
        self._http_client = http_client
        self.provide(self._engine)

    async def _engine(self) -> AsyncIterator[Engine]:
        async with Engine(
            self._source, api_key=self._api_key, http_client=self._http_client
        ) as engine:
            yield engine
