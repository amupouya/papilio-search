from typing import Annotated, Literal, TypeAlias, TypedDict

from typesense.types.collection import HNSWParamsSchema

FieldType: TypeAlias = Literal[
    "string",
    "string[]",
    "int32",
    "int32[]",
    "int64",
    "int64[]",
    "float",
    "float[]",
    "bool",
    "bool[]",
    "geopoint",
    "geopoint[]",
    "geopolygon",
    "object",
    "object[]",
    "auto",
    "string*",
    "image",
]


class Field(TypedDict, total=False):
    """Native schema options for a field."""

    type: FieldType
    locale: str
    optional: bool
    facet: bool
    infix: bool
    sort: bool
    index: bool
    store: bool
    stem: bool
    stem_dictionary: str
    symbols_to_index: list[str]
    token_separators: list[str]
    range_index: bool
    num_dim: int
    vec_dist: Literal["cosine", "ip"]
    hnsw_params: HNSWParamsSchema
    embed: dict[str, object]
    reference: str
    async_reference: bool


Text: TypeAlias = str
FacetText: TypeAlias = Annotated[str, Field(facet=True)]
InfixText: TypeAlias = Annotated[str, Field(infix=True)]
SortText: TypeAlias = Annotated[str, Field(sort=True)]
TextArray: TypeAlias = list[str]
Int32: TypeAlias = Annotated[int, Field(type="int32")]
Int32Array: TypeAlias = Annotated[list[int], Field(type="int32[]")]
Int64: TypeAlias = int
Int64Array: TypeAlias = list[int]
Float: TypeAlias = float
FloatArray: TypeAlias = list[float]
Bool: TypeAlias = bool
BoolArray: TypeAlias = list[bool]
GeoPoint: TypeAlias = Annotated[list[float], Field(type="geopoint")]
GeoPoints: TypeAlias = Annotated[list[list[float]], Field(type="geopoint[]")]
GeoPolygon: TypeAlias = Annotated[list[float], Field(type="geopolygon")]
Object: TypeAlias = Annotated[dict[str, object], Field(type="object")]
ObjectArray: TypeAlias = Annotated[list[dict[str, object]], Field(type="object[]")]
Auto: TypeAlias = Annotated[object, Field(type="auto")]
StringOrArray: TypeAlias = Annotated[str | list[str], Field(type="string*")]
Image: TypeAlias = Annotated[str, Field(type="image")]
