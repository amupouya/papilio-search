"""Asynchronous document repositories backed by Elasticsearch."""

from elasticsearch.dsl import M, aggs, field, mapped_field, query

from ._document import Document
from ._engine import Engine
from ._patch import Assignment, set_
from ._query import exists, match, phrase, prefix, range_, term, terms
from ._repo import Repo
from ._results import Hit, Page, ShardStats, WriteResult

__all__ = [
    "Assignment",
    "Document",
    "Engine",
    "Hit",
    "M",
    "Page",
    "Repo",
    "ShardStats",
    "WriteResult",
    "aggs",
    "exists",
    "field",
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
