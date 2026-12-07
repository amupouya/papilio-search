from collections.abc import Sequence
from typing import Generic, Literal, TypeVar, cast, get_args, get_origin

from elasticsearch import NotFoundError
from elasticsearch.dsl import AsyncSearch
from elasticsearch.dsl.document_base import InstrumentedField
from elasticsearch.dsl.query import Query
from typing_extensions import get_original_bases

from ._document import Document
from ._engine import Engine
from ._patch import Assignment
from ._results import Page, WritePayload, WriteResult, page_from_response, write_result

T = TypeVar("T", bound=Document)
Refresh = bool | Literal["true", "false", "wait_for"]
Sort = str | InstrumentedField | dict[str, dict[str, str]]


class Repo(Generic[T]):
    """Execute document operations for one model and one index or alias."""

    model: type[T]

    def __init_subclass__(cls) -> None:
        super().__init_subclass__()
        for base in get_original_bases(cls):
            origin: object = get_origin(base)
            if not isinstance(origin, type) or not issubclass(origin, Repo):
                continue
            args: tuple[object, ...] = get_args(base)
            if (
                len(args) == 1
                and isinstance(args[0], type)
                and issubclass(args[0], Document)
            ):
                cls.model = cast(type[T], args[0])
                break

    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self._client = engine.native
        self._index = self.model.index_name()

    async def get_by_id(self, id: str, /, *, routing: str | None = None) -> T | None:
        """Return a document if that ID exists in the index."""
        try:
            response = await self._client.get(index=self._index, id=id, routing=routing)
        except NotFoundError as error:
            match error.body:
                case {"found": False}:
                    return None
                case _:
                    raise
        return self.model.from_es(response)

    async def create(
        self,
        id: str,
        document: T,
        /,
        *,
        routing: str | None = None,
        refresh: Refresh = False,
    ) -> WriteResult:
        """Write a document at a new ID."""
        response = await self._client.create(
            index=self._index,
            id=id,
            document=document.to_dict(skip_empty=False),
            routing=routing,
            refresh=refresh,
        )
        return write_result(response.body)

    async def put(
        self,
        id: str,
        document: T,
        /,
        *,
        routing: str | None = None,
        refresh: Refresh = False,
    ) -> WriteResult:
        """Write a complete document at the supplied ID."""
        response = await self._client.index(
            index=self._index,
            id=id,
            document=document.to_dict(skip_empty=False),
            routing=routing,
            refresh=refresh,
        )
        return write_result(response.body)

    async def update_by_id(
        self,
        id: str,
        /,
        *changes: Assignment,
        routing: str | None = None,
        refresh: Refresh = False,
    ) -> WriteResult:
        """Apply the supplied assignments in a single partial update."""
        if not changes:
            raise ValueError("A partial update requires at least one assignment.")

        payload = {change.field: change.value for change in changes}
        response = await self._client.update(
            index=self._index, id=id, doc=payload, routing=routing, refresh=refresh
        )
        return write_result(response.body)

    async def delete_by_id(
        self,
        id: str,
        /,
        *,
        routing: str | None = None,
        refresh: Refresh = False,
    ) -> WriteResult:
        """Delete a document and report Elasticsearch's outcome."""
        try:
            response = await self._client.delete(
                index=self._index, id=id, routing=routing, refresh=refresh
            )
        except NotFoundError as error:
            match error.body:
                case {"result": "not_found"} as body:
                    return write_result(cast(WritePayload, body))
                case _:
                    raise
        return write_result(response.body)

    def stmt(self) -> AsyncSearch[T]:
        """Build a native search request bound to this repository."""
        return self.model.search(using=self._client, index=self._index)

    async def search(
        self,
        query: Query | None = None,
        /,
        *,
        filters: Sequence[Query] = (),
        sort: Sequence[Sort] = (),
        limit: int = 20,
        offset: int = 0,
        track_total_hits: bool | int | None = None,
    ) -> Page[T]:
        """Run one search and return a typed page."""
        if limit < 0 or offset < 0:
            raise ValueError("Search limit and offset must be nonnegative.")

        request = self.stmt()
        if query is not None:
            request = request.query(query)
        for condition in filters:
            request = request.filter(condition)
        if sort:
            request = request.sort(*sort)
        if track_total_hits is not None:
            request = request.extra(track_total_hits=track_total_hits)

        response = await request[offset : offset + limit].execute()
        return page_from_response(response)
