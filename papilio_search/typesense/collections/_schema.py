from collections.abc import Mapping, Sequence
from typing import TypedDict, TypeVar, Unpack, cast, get_type_hints

from typesense.types.collection import CollectionCreateSchema, VoiceQueryModelSchema

from .._repo import Repo
from ._field import NativeField, build_field

T = TypeVar("T", bound=Mapping[str, object])


class CollectionOptions(TypedDict, total=False):
    default_sorting_field: str
    enable_nested_fields: bool
    symbols_to_index: list[str]
    token_separators: list[str]
    voice_query_model: VoiceQueryModelSchema
    synonym_sets: list[str]


def schema(
    repository: type[Repo[T]],
    /,
    *,
    locale: str | None = None,
    extra_fields: Sequence[NativeField] = (),
    **options: Unpack[CollectionOptions],
) -> CollectionCreateSchema:
    """Build the native collection schema during deployment."""
    model = repository.model
    hints = get_type_hints(model, include_extras=True)
    optional = cast(frozenset[str], getattr(model, "__optional_keys__", ()))
    fields = [
        build_field(name, hint, name in optional, locale)
        for name, hint in hints.items()
        if name != "id"
    ]
    fields.extend(extra_fields)
    result: CollectionCreateSchema = {
        "name": repository.collection,
        "fields": fields,
        **options,
    }
    if "enable_nested_fields" not in result and any(
        field.get("type") in ("object", "object[]") for field in fields
    ):
        result["enable_nested_fields"] = True
    return result
