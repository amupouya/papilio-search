from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import asynccontextmanager
from typing import TypeVar, cast

from elasticsearch import AsyncElasticsearch, NotFoundError
from elasticsearch.dsl import AsyncSearch

from ._document import Document
from ._results import Hit, page_from_response

T = TypeVar("T", bound=Document)


@asynccontextmanager
async def iterate(
    client: AsyncElasticsearch,
    index: str,
    statement: AsyncSearch[T],
    *,
    size: int,
    keep_alive: str,
    routing: str | None,
) -> AsyncGenerator[AsyncIterator[Hit[T]], None]:
    if size <= 0:
        raise ValueError("PIT page size must be positive.")
    if "search_after" in statement.to_dict():
        raise ValueError("PIT traversal starts from the first hit.")
    opened = await client.open_point_in_time(
        index=index,
        keep_alive=keep_alive,
        routing=routing,
        allow_partial_search_results=False,
    )
    pit_id = cast(str, opened["id"])

    async def hits() -> AsyncGenerator[Hit[T], None]:
        nonlocal pit_id
        request = statement.using(client).index()
        request = request.params(
            routing=None,
            preference=None,
            allow_partial_search_results=False,
        )
        request = request.extra(from_=0, size=size, track_total_hits=False)
        while True:
            batch = request.extra(pit={"id": pit_id, "keep_alive": keep_alive})
            response = await batch.execute()
            pit_id = cast(str, response.to_dict().get("pit_id", pit_id))
            page = page_from_response(response)
            if page.timed_out or page.failed_shards or page.terminated_early:
                raise RuntimeError("The PIT search returned incomplete results.")
            if not page.hits:
                return
            for hit in page.hits:
                yield hit
            sort = page.hits[-1].sort
            if sort is None:
                raise RuntimeError("The PIT response omitted the sort values.")
            request = request.extra(search_after=sort)

    stream = hits()
    try:
        yield stream
    finally:
        try:
            await stream.aclose()
        finally:
            try:
                await client.close_point_in_time(id=pit_id)
            except NotFoundError:
                pass
