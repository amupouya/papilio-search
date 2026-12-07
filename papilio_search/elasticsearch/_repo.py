from collections.abc import AsyncIterator, Sequence
from contextlib import AbstractAsyncContextManager
from typing import Generic, TypeVar, cast, get_args, get_origin

from elasticsearch import NotFoundError
from elasticsearch.dsl import AsyncSearch
from elasticsearch.dsl.document_base import InstrumentedField
from elasticsearch.dsl.query import Query
from typing_extensions import get_original_bases

from ._bulk import (
    BulkItem,
    Items,
    Patch,
    Refresh,
    Upsert,
    Write,
    bulk,
    delete_action,
    map_actions,
    patch_action,
    patch_actions,
    upsert_action,
    write_action,
)
from ._by_query import ByQueryResult, Conflicts, by_query
from ._document import Document
from ._engine import Engine
from ._patch import Assignment, patch_values, validate_revision
from ._pit import iterate
from ._query import bound_search
from ._reads import ReadItem, read_many
from ._results import (
    Hit,
    Page,
    WritePayload,
    WriteResult,
    page_from_response,
    write_result,
)

T = TypeVar("T", bound=Document)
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

    async def get_by_ids(
        self, ids: Sequence[str], /, *, routing: str | None = None
    ) -> tuple[ReadItem[T], ...]:
        """Return one outcome for every requested ID, in input order."""
        items = await read_many(self._client, self.model, self._index, ids, routing)
        return items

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
        if_seq_no: int | None = None,
        if_primary_term: int | None = None,
    ) -> WriteResult:
        """Write a complete document at the supplied ID."""
        validate_revision(if_seq_no, if_primary_term)
        response = await self._client.index(
            index=self._index,
            id=id,
            document=document.to_dict(skip_empty=False),
            routing=routing,
            refresh=refresh,
            if_seq_no=if_seq_no,
            if_primary_term=if_primary_term,
        )
        return write_result(response.body)

    async def update_by_id(
        self,
        id: str,
        /,
        *changes: Assignment,
        routing: str | None = None,
        refresh: Refresh = False,
        if_seq_no: int | None = None,
        if_primary_term: int | None = None,
    ) -> WriteResult:
        """Apply the supplied assignments in a single partial update."""
        validate_revision(if_seq_no, if_primary_term)
        payload = patch_values(changes)
        response = await self._client.update(
            index=self._index,
            id=id,
            doc=payload,
            routing=routing,
            refresh=refresh,
            if_seq_no=if_seq_no,
            if_primary_term=if_primary_term,
        )
        return write_result(response.body)

    async def upsert_by_id(
        self,
        id: str,
        document: T,
        /,
        *changes: Assignment,
        routing: str | None = None,
        refresh: Refresh = False,
    ) -> WriteResult:
        """Insert the document if absent, or apply the changes if present."""
        values = patch_values(changes)
        insert = document.to_dict(skip_empty=False)
        response = await self._client.update(
            index=self._index,
            id=id,
            doc=values,
            upsert=insert,
            routing=routing,
            refresh=refresh,
        )
        return write_result(response.body)

    async def delete_by_id(
        self,
        id: str,
        /,
        *,
        routing: str | None = None,
        refresh: Refresh = False,
        if_seq_no: int | None = None,
        if_primary_term: int | None = None,
    ) -> WriteResult:
        """Delete a document and report Elasticsearch's outcome."""
        validate_revision(if_seq_no, if_primary_term)
        try:
            response = await self._client.delete(
                index=self._index,
                id=id,
                routing=routing,
                refresh=refresh,
                if_seq_no=if_seq_no,
                if_primary_term=if_primary_term,
            )
        except NotFoundError as error:
            match error.body:
                case {"result": "not_found"} as body:
                    return write_result(cast(WritePayload, body))
                case _:
                    raise
        return write_result(response.body)

    def create_many(
        self,
        items: Items[Write[T]],
        /,
        *,
        refresh: Refresh = False,
        chunk_size: int = 500,
    ) -> AsyncIterator[BulkItem]:
        actions = map_actions(items, lambda item: write_action(item, "create"))
        return bulk(
            self._client, self._index, actions, refresh=refresh, chunk_size=chunk_size
        )

    def put_many(
        self,
        items: Items[Write[T]],
        /,
        *,
        refresh: Refresh = False,
        chunk_size: int = 500,
    ) -> AsyncIterator[BulkItem]:
        actions = map_actions(items, lambda item: write_action(item, "index"))
        return bulk(
            self._client, self._index, actions, refresh=refresh, chunk_size=chunk_size
        )

    def update_many(
        self,
        items: Items[Patch],
        /,
        *,
        refresh: Refresh = False,
        chunk_size: int = 500,
    ) -> AsyncIterator[BulkItem]:
        actions = map_actions(items, patch_action)
        return bulk(
            self._client, self._index, actions, refresh=refresh, chunk_size=chunk_size
        )

    def update_by_ids(
        self,
        ids: Items[str],
        /,
        *changes: Assignment,
        routing: str | None = None,
        refresh: Refresh = False,
        chunk_size: int = 500,
    ) -> AsyncIterator[BulkItem]:
        actions = patch_actions(ids, changes, routing)
        return bulk(
            self._client, self._index, actions, refresh=refresh, chunk_size=chunk_size
        )

    def upsert_many(
        self,
        items: Items[Upsert[T]],
        /,
        *,
        refresh: Refresh = False,
        chunk_size: int = 500,
    ) -> AsyncIterator[BulkItem]:
        actions = map_actions(items, upsert_action)
        return bulk(
            self._client, self._index, actions, refresh=refresh, chunk_size=chunk_size
        )

    def delete_by_ids(
        self,
        ids: Items[str],
        /,
        *,
        routing: str | None = None,
        refresh: Refresh = False,
        chunk_size: int = 500,
    ) -> AsyncIterator[BulkItem]:
        actions = map_actions(ids, lambda id: delete_action(id, routing))
        return bulk(
            self._client, self._index, actions, refresh=refresh, chunk_size=chunk_size
        )

    def stmt(self) -> AsyncSearch[T]:
        """Build a native search request bound to this repository."""
        return bound_search(self._client, self.model, self._index)

    def iterate(
        self,
        statement: AsyncSearch[T] | None = None,
        /,
        *,
        size: int = 500,
        keep_alive: str = "1m",
        routing: str | None = None,
    ) -> AbstractAsyncContextManager[AsyncIterator[Hit[T]]]:
        """Iterate over a snapshot and close it on context exit."""
        request = self.stmt() if statement is None else statement
        return iterate(
            self._client,
            self._index,
            request,
            size=size,
            keep_alive=keep_alive,
            routing=routing,
        )

    async def count(
        self, query: Query | None = None, /, *, routing: str | None = None
    ) -> int:
        """Count documents matching the query."""
        clause = None if query is None else query.to_dict()
        response = await self._client.count(
            index=self._index, query=clause, routing=routing
        )
        if response["_shards"]["failed"]:
            raise RuntimeError("The count request returned incomplete results.")
        return cast(int, response["count"])

    async def update_by_query(
        self,
        query: Query,
        /,
        *changes: Assignment,
        conflicts: Conflicts = "abort",
        refresh: bool = False,
        routing: str | None = None,
        max_docs: int | None = None,
    ) -> ByQueryResult:
        """Set top-level fields on the documents matched by the query."""
        values = patch_values(changes)
        request = self._client.update_by_query(
            index=self._index,
            query=query.to_dict(),
            conflicts=conflicts,
            refresh=refresh,
            routing=routing,
            max_docs=max_docs,
            script={
                "source": "ctx._source.putAll(params.values)",
                "params": {"values": values},
            },
        )
        result = await by_query(request)
        return result

    async def delete_by_query(
        self,
        query: Query,
        /,
        *,
        conflicts: Conflicts = "abort",
        refresh: bool = False,
        routing: str | None = None,
        max_docs: int | None = None,
    ) -> ByQueryResult:
        """Delete documents matched by the query and report the outcomes."""
        request = self._client.delete_by_query(
            index=self._index,
            query=query.to_dict(),
            conflicts=conflicts,
            refresh=refresh,
            routing=routing,
            max_docs=max_docs,
        )
        result = await by_query(request)
        return result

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
