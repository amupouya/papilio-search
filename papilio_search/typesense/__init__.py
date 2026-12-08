"""Typed repositories backed by the official asynchronous Typesense client."""

from typesense.configuration import ConfigDict
from typesense.types.document import SearchParameters

from . import collections, exceptions
from ._document import Document
from ._engine import Engine
from ._fields import (
    Auto,
    Bool,
    BoolArray,
    FacetText,
    Field,
    Float,
    FloatArray,
    GeoPoint,
    GeoPoints,
    GeoPolygon,
    Image,
    InfixText,
    Int32,
    Int32Array,
    Int64,
    Int64Array,
    Object,
    ObjectArray,
    SortText,
    StringOrArray,
    Text,
    TextArray,
)
from ._import import Action, DirtyValues, ImportItem
from ._repo import Repo
from ._results import GroupedHit, Hit, SearchResult

__all__ = [
    "Action",
    "Auto",
    "Bool",
    "BoolArray",
    "ConfigDict",
    "DirtyValues",
    "Document",
    "Engine",
    "FacetText",
    "Field",
    "Float",
    "FloatArray",
    "GeoPoint",
    "GeoPoints",
    "GeoPolygon",
    "GroupedHit",
    "Hit",
    "Image",
    "ImportItem",
    "InfixText",
    "Int32",
    "Int32Array",
    "Int64",
    "Int64Array",
    "Object",
    "ObjectArray",
    "Repo",
    "SearchParameters",
    "SearchResult",
    "SortText",
    "StringOrArray",
    "Text",
    "TextArray",
    "collections",
    "exceptions",
]
