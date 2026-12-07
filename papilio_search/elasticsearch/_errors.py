from collections.abc import Mapping
from dataclasses import dataclass
from typing import cast

from elasticsearch import ApiError, TransportError


@dataclass(frozen=True, slots=True)
class ErrorInfo:
    code: str
    reason: str
    status: int | None = None
    index: str | None = None
    id: str | None = None


def error_info(
    payload: object,
    *,
    status: int | None = None,
    index: str | None = None,
    id: str | None = None,
) -> ErrorInfo:
    if isinstance(payload, Mapping):
        data = cast(Mapping[str, object], payload)
        code = data.get("type")
        reason = data.get("reason")
        target = data.get("index")
        return ErrorInfo(
            code if isinstance(code, str) else "elasticsearch_error",
            reason if isinstance(reason, str) else str(data),
            status,
            index if index is not None else target if isinstance(target, str) else None,
            id,
        )
    return ErrorInfo("elasticsearch_error", str(payload), status, index, id)


def error(exc: ApiError | TransportError, /) -> ErrorInfo:
    """Read structured details from a native Elasticsearch exception."""
    if isinstance(exc, ApiError):
        body: object = exc.body
        if isinstance(body, Mapping):
            data = cast(Mapping[str, object], body)
            return error_info(data.get("error", data), status=exc.status_code)
        return error_info(body, status=exc.status_code)
    return ErrorInfo(type(exc).__name__, str(exc))
