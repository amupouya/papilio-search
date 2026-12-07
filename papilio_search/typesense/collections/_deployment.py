from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TypeVar, Unpack

from typesense.exceptions import ObjectAlreadyExists, ObjectNotFound
from typesense.types.collection import CollectionSchema

from .._engine import Engine
from .._repo import Repo
from ._field import NativeField
from ._schema import CollectionOptions, schema

T = TypeVar("T", bound=Mapping[str, object])


@dataclass(frozen=True, slots=True)
class CreateResult:
    created: bool
    schema: CollectionSchema


async def create_missing(
    engine: Engine,
    repository: type[Repo[T]],
    /,
    *,
    locale: str | None = None,
    extra_fields: Sequence[NativeField] = (),
    **options: Unpack[CollectionOptions],
) -> CreateResult:
    """Create the declared collection or return the existing schema."""
    collections = engine.native.collections
    target = collections[repository.collection]
    try:
        existing = await target.retrieve()
    except ObjectNotFound:
        definition = schema(
            repository, locale=locale, extra_fields=extra_fields, **options
        )
        try:
            created = await collections.create(definition)
        except ObjectAlreadyExists:
            existing = await target.retrieve()
        else:
            return CreateResult(True, created)
    return CreateResult(False, existing)
