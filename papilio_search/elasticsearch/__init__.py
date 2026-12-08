"""Asynchronous document repositories backed by Elasticsearch."""

from elasticsearch.dsl import M, aggs, field, mapped_field, query

from . import exceptions, indices
from ._bulk import BulkItem, Patch, Upsert, Write
from ._by_query import ByQueryResult
from ._document import Document
from ._engine import Engine
from ._errors import ErrorInfo, error
from ._options import ClientOptions
from ._patch import Assignment, set_
from ._query import exists, match, phrase, prefix, range_, term, terms
from ._reads import ReadItem
from ._repo import Repo
from ._results import Hit, Page, ShardStats, WriteResult

__all__ = [
    "Assignment",
    "BulkItem",
    "ByQueryResult",
    "ClientOptions",
    "Document",
    "Engine",
    "ErrorInfo",
    "Hit",
    "M",
    "Page",
    "Patch",
    "ReadItem",
    "Repo",
    "ShardStats",
    "Upsert",
    "Write",
    "WriteResult",
    "aggs",
    "error",
    "exceptions",
    "exists",
    "field",
    "indices",
    "mapped_field",
    "match",
    "phrase",
    "prefix",
    "query",
    "range_",
    "set_",
    "term",
    "terms",
]
