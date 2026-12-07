from collections.abc import Sequence
from dataclasses import dataclass
from typing import Generic, NotRequired, TypedDict, TypeVar, cast

from elasticsearch.dsl.response import Response

from ._document import Document

T = TypeVar("T", bound=Document)
SortValue = str | int | float | bool | None


@dataclass(frozen=True, slots=True)
class ShardStats:
    total: int
    successful: int
    failed: int
    skipped: int | None = None


@dataclass(frozen=True, slots=True)
class WriteResult:
    id: str
    index: str
    result: str
    seq_no: int | None
    primary_term: int | None
    version: int | None = None
    forced_refresh: bool | None = None
    shards: ShardStats | None = None


@dataclass(frozen=True, slots=True)
class Hit(Generic[T]):
    id: str
    score: float | None
    document: T
    index: str | None = None
    sort: Sequence[SortValue] | None = None


@dataclass(frozen=True, slots=True)
class Page(Generic[T]):
    hits: tuple[Hit[T], ...]
    total: int | None
    total_relation: str | None
    timed_out: bool
    failed_shards: int
    took_ms: int | None = None
    max_score: float | None = None
    terminated_early: bool | None = None
    shards: ShardStats | None = None


class _ShardPayload(TypedDict):
    total: int
    successful: int
    failed: int
    skipped: NotRequired[int]


class WritePayload(TypedDict):
    _id: str
    _index: str
    result: str
    _seq_no: NotRequired[int]
    _primary_term: NotRequired[int]
    _version: NotRequired[int]
    forced_refresh: NotRequired[bool]
    _shards: NotRequired[_ShardPayload]


class _Total(TypedDict):
    value: int
    relation: str


class _HitPayload(TypedDict):
    _id: str
    _index: str
    _score: NotRequired[float | None]
    sort: NotRequired[Sequence[SortValue]]


class _Hits(TypedDict):
    hits: list[_HitPayload]
    total: NotRequired[_Total]
    max_score: NotRequired[float | None]


class _SearchPayload(TypedDict):
    hits: _Hits
    took: int
    timed_out: bool
    terminated_early: NotRequired[bool]
    _shards: _ShardPayload


def _shard_stats(payload: _ShardPayload) -> ShardStats:
    return ShardStats(
        total=payload["total"],
        successful=payload["successful"],
        failed=payload["failed"],
        skipped=payload.get("skipped"),
    )


def write_result(payload: WritePayload) -> WriteResult:
    shards = payload.get("_shards")
    return WriteResult(
        id=payload["_id"],
        index=payload["_index"],
        result=payload["result"],
        seq_no=payload.get("_seq_no"),
        primary_term=payload.get("_primary_term"),
        version=payload.get("_version"),
        forced_refresh=payload.get("forced_refresh"),
        shards=_shard_stats(shards) if shards is not None else None,
    )


def page_from_response(response: Response[T]) -> Page[T]:
    metadata = cast(_SearchPayload, response.to_dict())
    hits = metadata["hits"]
    total = hits.get("total")
    shards = _shard_stats(metadata["_shards"])
    return Page(
        hits=tuple(
            Hit(
                id=hit["_id"],
                score=hit.get("_score"),
                document=doc,
                index=hit["_index"],
                sort=hit.get("sort"),
            )
            for doc, hit in zip(response.hits, hits["hits"], strict=True)
        ),
        total=total["value"] if total is not None else None,
        total_relation=total["relation"] if total is not None else None,
        timed_out=metadata["timed_out"],
        failed_shards=shards.failed,
        took_ms=metadata["took"],
        max_score=hits.get("max_score"),
        terminated_early=metadata.get("terminated_early"),
        shards=shards,
    )
