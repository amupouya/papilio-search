from dataclasses import dataclass
from typing import Literal, cast

from elasticsearch import NotFoundError

from .._document import Document
from .._engine import Engine
from .._errors import error
from ._deployment import exact_name

MappingStatus = Literal["missing", "unchanged", "additive", "reindex"]


@dataclass(frozen=True, slots=True)
class MappingPlan:
    index: str
    status: MappingStatus
    additions: dict[str, object]
    differences: tuple[str, ...]


def _delta(
    current: dict[str, object],
    desired: dict[str, object],
    path: str,
    differences: list[str],
) -> dict[str, object]:
    additions: dict[str, object] = {}
    for key, expected in desired.items():
        actual = current.get(key)
        location = f"{path}.{key}" if path else key
        if key == "properties":
            fields = cast(dict[str, object], expected)
            actual_fields = cast(dict[str, object], actual or {})
            added = _fields_delta(actual_fields, fields, location, differences)
            if added:
                additions[key] = added
        elif key == "type" and expected == "object" and actual is None:
            continue
        elif expected != actual:
            differences.append(location)
    return additions


def _fields_delta(
    current: dict[str, object],
    desired: dict[str, object],
    path: str,
    differences: list[str],
) -> dict[str, object]:
    additions: dict[str, object] = {}
    for field, mapping in desired.items():
        if field not in current:
            additions[field] = mapping
            continue
        actual = cast(dict[str, object], current[field])
        expected = cast(dict[str, object], mapping)
        location = f"{path}.{field}"
        if actual.get("type", "object") != expected.get("type", "object"):
            differences.append(f"{location}.type")
            continue
        changes = _delta(actual, expected, location, differences)
        if changes:
            if expected.get("type") == "nested":
                changes["type"] = "nested"
            additions[field] = changes
    return additions


async def plan(
    engine: Engine,
    model: type[Document],
    /,
    *,
    name: str | None = None,
) -> MappingPlan:
    """Compare declared properties with one existing index's mapping."""
    target = model.index_name() if name is None else name
    exact_name(target)
    definition_body = model.index_definition()
    desired = cast(dict[str, object], definition_body.get("mappings", {}))
    try:
        response = await engine.native.indices.get_mapping(index=target)
    except NotFoundError as exc:
        if error(exc).code != "index_not_found_exception":
            raise
        return MappingPlan(target, "missing", {}, ())
    if len(response) != 1:
        raise ValueError(f"Expected one concrete index behind {target!r}.")
    index, metadata = next(iter(response.items()))
    current = cast(dict[str, object], metadata["mappings"])
    differences: list[str] = []
    additions = _delta(current, desired, "", differences)
    if differences:
        status = "reindex"
    elif additions:
        status = "additive"
    else:
        status = "unchanged"
    return MappingPlan(index, status, additions, tuple(differences))


async def apply(engine: Engine, change: MappingPlan, /) -> None:
    """Apply the additive properties from a mapping plan."""
    if change.status == "unchanged":
        return
    if change.status != "additive":
        raise ValueError(f"Cannot apply a mapping plan with status {change.status!r}.")
    exact_name(change.index)
    await engine.native.indices.put_mapping(index=change.index, body=change.additions)
