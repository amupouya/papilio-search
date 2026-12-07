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
