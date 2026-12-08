from types import TracebackType
from typing import Self, Unpack

from elasticsearch import AsyncElasticsearch

from ._options import ClientOptions


class Engine:
    """Own a client opened from a URL, or borrow an existing async client."""

    def __init__(
        self,
        source: str | AsyncElasticsearch,
        /,
        **client_options: Unpack[ClientOptions],
    ) -> None:
        if isinstance(source, AsyncElasticsearch):
            if client_options:
                raise TypeError("Client options require a URL, rather than a client.")
            self._native = source
            self._owns_client = False
        else:
            # The transport supports registered node names as well as node classes.
            self._native = AsyncElasticsearch(source, **client_options)  # pyright: ignore[reportArgumentType]
            self._owns_client = True

    @property
    def native(self) -> AsyncElasticsearch:
        """Return the client for native Elasticsearch operations."""
        return self._native

    async def close(self) -> None:
        """Close the client if the engine opened it."""
        if self._owns_client:
            await self._native.close()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.close()
