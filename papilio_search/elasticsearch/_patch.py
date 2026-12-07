from collections.abc import Sequence
from dataclasses import dataclass

from elasticsearch.dsl.document_base import InstrumentedField


@dataclass(frozen=True, slots=True)
class Assignment:
    """An explicit change to a top-level document field."""

    field: str
    value: object


def set_(field: InstrumentedField, value: object, /) -> Assignment:
    """Build a patch assignment from a mapped field."""
    name = str(field)
    if "." in name:
        raise ValueError("A field assignment requires a top-level field.")
    return Assignment(name, value)


def patch_values(changes: Sequence[Assignment]) -> dict[str, object]:
    if not changes:
        raise ValueError("A partial update requires at least one assignment.")
    return {change.field: change.value for change in changes}


def validate_revision(if_seq_no: int | None, if_primary_term: int | None) -> None:
    if (if_seq_no is None) != (if_primary_term is None):
        raise ValueError("Supply both if_seq_no and if_primary_term.")
