from types import TracebackType
from typing import Self

from httpx import AsyncClient as HTTPClient
from typesense import AsyncClient
from typesense.configuration import ConfigDict

EngineSource = str | ConfigDict | AsyncClient


class Engine:
    """Own a Typesense client constructed here or borrow an existing client."""

    def __init__(
        self,
        source: EngineSource,
        /,
        *,
        api_key: str | None = None,
        http_client: HTTPClient | None = None,
    ) -> None:
        if isinstance(source, AsyncClient):
            if api_key is not None or http_client is not None:
                raise TypeError("Pass client options when constructing the client.")
            self._native = source
            self._owns_client = False
            return

        if isinstance(source, str):
            if api_key is None:
                raise TypeError("Pass api_key with a Typesense URL.")
            config: ConfigDict = {"nodes": [source], "api_key": api_key}
        else:
            if api_key is not None:
                raise TypeError("Set api_key inside the Typesense configuration.")
            config = source

        self._native = AsyncClient(config, http_client=http_client)
        self._owns_client = True

    @property
    def native(self) -> AsyncClient:
        """Return the official async Typesense client."""
        return self._native

    async def close(self) -> None:
        if self._owns_client:
            await self._native.api_call.aclose()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.close()
