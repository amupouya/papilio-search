from collections.abc import Sequence
from datetime import date
from typing import TypedDict, TypeVar, Unpack, cast

from elasticsearch import AsyncElasticsearch
from elasticsearch.dsl import AsyncSearch
from elasticsearch.dsl.document_base import InstrumentedField
from elasticsearch.dsl.query import (
    Exists,
    Match,
    MatchPhrase,
    Prefix,
    Range,
    Term,
    Terms,
)
from elasticsearch.dsl.wrappers import Range as Bounds

from ._document import Document

T = TypeVar("T", bound=Document)
FieldRef = str | InstrumentedField
TermValue = str | int | float | bool
Bound = int | float | str | date


def bound_search(
    client: AsyncElasticsearch, model: type[T], index: str
) -> AsyncSearch[T]:
    # The DSL looks up hits without an ES type under None. Bind the model there
    # because a hit reached through an alias carries the concrete index name.
    doc_types = cast(dict[str, type | str], {None: model})
    statement = AsyncSearch[T](using=client, index=index, doc_type=doc_types)
    statement = statement.doc_type(model)
    return statement.source(exclude_vectors=False)


class RangeBounds(TypedDict, total=False):
    gt: Bound
    gte: Bound
    lt: Bound
    lte: Bound


def match(field: FieldRef, text: str, /) -> Match:
    """Build a native full-text query."""
    return Match(field, {"query": text})


def phrase(field: FieldRef, text: str, /) -> MatchPhrase:
    """Build a full-text phrase query."""
    return MatchPhrase(field, {"query": text})


def term(field: FieldRef, value: TermValue, /) -> Term:
    """Build a native exact-value query."""
    return Term(field, {"value": value})


def terms(field: FieldRef, values: Sequence[TermValue], /) -> Terms:
    """Match any of the supplied exact values."""
    return Terms(field, values)


def range_(field: FieldRef, /, **bounds: Unpack[RangeBounds]) -> Range:
    """Match values within the supplied bounds."""
    return Range(field, Bounds(**bounds))


def exists(field: FieldRef, /) -> Exists:
    """Match documents with an indexed value for the field."""
    return Exists(field=field)


def prefix(field: FieldRef, value: str, /) -> Prefix:
    """Match indexed terms with the supplied prefix."""
    return Prefix(field, {"value": value})
