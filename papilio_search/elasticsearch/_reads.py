from collections.abc import Sequence
from dataclasses import dataclass
from typing import Generic, NotRequired, TypedDict, TypeVar, cast

from elasticsearch import AsyncElasticsearch

from ._document import Document
from ._errors import ErrorInfo, error_info

T = TypeVar("T", bound=Document)


@dataclass(frozen=True, slots=True)
class ReadItem(Generic[T]):
    id: str
    index: str
    document: T | None = None
    error: ErrorInfo | None = None


class _ReadPayload(TypedDict):
    _id: str
    _index: str
    found: NotRequired[bool]
    error: NotRequired[object]
    status: NotRequired[int]


async def read_many(
    client: AsyncElasticsearch,
    model: type[T],
    index: str,
    ids: Sequence[str],
    routing: str | None,
) -> tuple[ReadItem[T], ...]:
    if not ids:
        return ()
    response = await client.mget(index=index, ids=ids, routing=routing)
    items = cast(list[_ReadPayload], response["docs"])
    return tuple(_read_item(model, item) for item in items)


def _read_item(model: type[T], item: _ReadPayload) -> ReadItem[T]:
    id, index = item["_id"], item["_index"]
    if "error" in item:
        info = error_info(item["error"], status=item.get("status"), index=index, id=id)
        return ReadItem(id, index, error=info)
    if item.get("found"):
        document = model.from_es(cast(dict[str, object], item))
        return ReadItem(id, index, document)
    return ReadItem(id, index)
