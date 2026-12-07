from collections.abc import AsyncIterable, AsyncIterator, Callable, Iterable
from dataclasses import dataclass
from typing import Generic, Literal, NotRequired, TypedDict, TypeVar, cast

from elasticsearch import AsyncElasticsearch
from elasticsearch.helpers import async_streaming_bulk

from ._document import Document
from ._errors import ErrorInfo, error_info
from ._patch import Assignment, patch_values, validate_revision
from ._results import WritePayload, WriteResult, write_result

T = TypeVar("T", bound=Document)
ItemT = TypeVar("ItemT")
Items = Iterable[ItemT] | AsyncIterable[ItemT]
Operation = Literal["create", "index", "update", "delete"]
Refresh = bool | Literal["true", "false", "wait_for"]


@dataclass(frozen=True, slots=True)
class Write(Generic[T]):
    id: str
    document: T
    routing: str | None = None
    if_seq_no: int | None = None
    if_primary_term: int | None = None


@dataclass(frozen=True, slots=True)
class Patch:
    id: str
    changes: tuple[Assignment, ...]
    routing: str | None = None
    if_seq_no: int | None = None
    if_primary_term: int | None = None


@dataclass(frozen=True, slots=True)
class Upsert(Generic[T]):
    id: str
    document: T
    changes: tuple[Assignment, ...]
    routing: str | None = None


@dataclass(frozen=True, slots=True)
class BulkItem:
    id: str
    index: str
    operation: Operation
    status: int
    result: WriteResult | None = None
    error: ErrorInfo | None = None


class _BulkPayload(TypedDict):
    _id: str
    _index: str
    status: int
    error: NotRequired[object]


def write_action(
    item: Write[T], operation: Literal["create", "index"]
) -> dict[str, object]:
    action = _action(operation, item.id, item.routing)
    if operation == "create":
        if item.if_seq_no is not None or item.if_primary_term is not None:
            raise ValueError("A create action does not accept a revision.")
    else:
        _set_revision(action, item.if_seq_no, item.if_primary_term)
    action["_source"] = item.document.to_dict(skip_empty=False)
    return action


def patch_action(item: Patch) -> dict[str, object]:
    action = _action("update", item.id, item.routing)
    _set_revision(action, item.if_seq_no, item.if_primary_term)
    action["doc"] = patch_values(item.changes)
    return action


def upsert_action(item: Upsert[T]) -> dict[str, object]:
    action = _action("update", item.id, item.routing)
    action["doc"] = patch_values(item.changes)
    action["upsert"] = item.document.to_dict(skip_empty=False)
    return action


def delete_action(id: str, routing: str | None) -> dict[str, object]:
    return _action("delete", id, routing)


def _action(operation: Operation, id: str, routing: str | None) -> dict[str, object]:
    action: dict[str, object] = {"_op_type": operation, "_id": id}
    if routing is not None:
        action["routing"] = routing
    return action


def _set_revision(
    action: dict[str, object], if_seq_no: int | None, if_primary_term: int | None
) -> None:
    validate_revision(if_seq_no, if_primary_term)
    if if_seq_no is not None:
        action["if_seq_no"] = if_seq_no
        action["if_primary_term"] = if_primary_term


def patch_actions(
    ids: Items[str], changes: tuple[Assignment, ...], routing: str | None
) -> AsyncIterator[dict[str, object]]:
    values = patch_values(changes)

    def patch(id: str) -> dict[str, object]:
        action = _action("update", id, routing)
        action["doc"] = values
        return action

    return map_actions(ids, patch)


async def map_actions(
    items: Items[ItemT], encode: Callable[[ItemT], dict[str, object]]
) -> AsyncIterator[dict[str, object]]:
    if isinstance(items, AsyncIterable):
        async for item in items:
            yield encode(item)
    else:
        for item in items:
            yield encode(item)


async def bulk(
    client: AsyncElasticsearch,
    index: str,
    actions: AsyncIterable[dict[str, object]],
    *,
    refresh: Refresh,
    chunk_size: int,
) -> AsyncIterator[BulkItem]:
    if chunk_size <= 0:
        raise ValueError("Bulk chunk size must be positive.")
    responses = async_streaming_bulk(
        client,
        actions,
        index=index,
        chunk_size=chunk_size,
        refresh=refresh,
        raise_on_error=False,
        raise_on_exception=True,
    )
    async for _, response in responses:
        item = cast(dict[Operation, _BulkPayload], response)
        operation, payload = next(iter(item.items()))
        id, target, status = payload["_id"], payload["_index"], payload["status"]
        if "error" in payload:
            info = error_info(payload["error"], status=status, index=target, id=id)
            yield BulkItem(id, target, operation, status, error=info)
        else:
            result = write_result(cast(WritePayload, payload))
            yield BulkItem(id, target, operation, status, result=result)
