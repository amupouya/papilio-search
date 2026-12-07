from collections.abc import Mapping
from typing import cast, get_args, get_origin

from typesense.types.collection import (
    ReferenceCollectionFieldSchema,
    RegularCollectionFieldSchema,
)
from typing_extensions import is_typeddict
from typing_inspection.introspection import (
    AnnotationSource,
    inspect_annotation,
    is_union_origin,
)

from .._fields import Field

NativeField = RegularCollectionFieldSchema | ReferenceCollectionFieldSchema

_TYPE_NAMES: dict[object, str] = {
    str: "string",
    int: "int64",
    float: "float",
    bool: "bool",
    dict: "object",
    Mapping: "object",
}


def _type_name(hint: object) -> str:
    origin: object = get_origin(hint)
    if origin is list:
        (item,) = cast(tuple[object], get_args(hint))
        return f"{_type_name(item)}[]"
    if is_typeddict(hint):
        return "object"
    return _TYPE_NAMES[origin or hint]


def build_field(
    name: str, hint: object, optional: bool, locale: str | None
) -> NativeField:
    annotation = inspect_annotation(hint, annotation_source=AnnotationSource.TYPED_DICT)
    value: object = annotation.type
    options: Field = {}
    for item in annotation.metadata:
        if isinstance(item, dict):
            options.update(cast(Field, item))

    optional = "not_required" in annotation.qualifiers or (
        optional and "required" not in annotation.qualifiers
    )
    if is_union_origin(get_origin(value)):
        args: tuple[object, ...] = get_args(value)
        if type(None) in args:
            optional = True
            remaining = tuple(item for item in args if item is not type(None))
            if len(remaining) == 1:
                value = remaining[0]

    try:
        field_type = options.get("type") or _type_name(value)
    except (KeyError, ValueError, TypeError) as exc:
        raise TypeError(f"Cannot infer a Typesense type for field {name!r}.") from exc

    field: dict[str, object] = {**options, "name": name, "type": field_type}
    if optional:
        field.setdefault("optional", True)
    if locale is not None and field_type in ("string", "string[]", "string*"):
        field.setdefault("locale", locale)
    return cast(NativeField, field)
