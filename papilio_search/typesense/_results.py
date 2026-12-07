from typing import Generic, NotRequired, TypedDict, TypeVar

from typesense.types.document import (
    Conversation,
    Highlight,
    HighlightExtended,
    ParsedNLQuery,
    SearchResponseFacetCountSchema,
    TextMatchInfo,
)

T = TypeVar("T")


class Hit(TypedDict, Generic[T]):
    document: T
    highlights: NotRequired[list[HighlightExtended]]
    highlight: NotRequired[dict[str, Highlight]]
    text_match: NotRequired[int]
    text_match_info: NotRequired[TextMatchInfo]
    vector_distance: NotRequired[float]


class GroupedHit(TypedDict, Generic[T]):
    group_key: list[object]
    hits: list[Hit[T]]
    found: NotRequired[int]


class SearchResult(TypedDict, Generic[T]):
    """The native response with a document type that supports all field shapes."""

    found: int
    out_of: int
    search_time_ms: int
    page: NotRequired[int]
    hits: NotRequired[list[Hit[T]]]
    facet_counts: NotRequired[list[SearchResponseFacetCountSchema]]
    found_docs: NotRequired[int]
    search_cutoff: NotRequired[bool]
    grouped_hits: NotRequired[list[GroupedHit[T]]]
    conversation: NotRequired[Conversation]
    parsed_nl_query: NotRequired[ParsedNLQuery]
