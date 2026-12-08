"""Native Typesense SDK exceptions, exposed without translation."""

from typesense.exceptions import (
    ConfigError,
    HTTPStatus0Error,
    InvalidParameter,
    ObjectAlreadyExists,
    ObjectNotFound,
    ObjectUnprocessable,
    RequestForbidden,
    RequestMalformed,
    RequestUnauthorized,
    ServerError,
    ServiceUnavailable,
    Timeout,
    TypesenseClientError,
)

__all__ = [
    "ConfigError",
    "HTTPStatus0Error",
    "InvalidParameter",
    "ObjectAlreadyExists",
    "ObjectNotFound",
    "ObjectUnprocessable",
    "RequestForbidden",
    "RequestMalformed",
    "RequestUnauthorized",
    "ServerError",
    "ServiceUnavailable",
    "Timeout",
    "TypesenseClientError",
]
