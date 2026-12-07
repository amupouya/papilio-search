from typing import NotRequired

from typing_extensions import TypedDict


class Document(TypedDict):
    """Base for typed Typesense documents with an optional server-generated ID."""

    id: NotRequired[str]
