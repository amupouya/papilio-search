from __future__ import annotations

from collections.abc import Callable, Collection, Mapping
from ssl import SSLContext
from typing import Any, TypedDict

from elastic_transport import (
    AsyncTransport,
    BaseNode,
    NodeConfig,
    NodePool,
    NodeSelector,
    Serializer,
)
from elastic_transport.client_utils import DefaultType


class ClientOptions(TypedDict, total=False):
    """Public construction options for AsyncElasticsearch."""

    cloud_id: str | None
    api_key: str | tuple[str, str] | None
    basic_auth: str | tuple[str, str] | None
    bearer_auth: str | None
    opaque_id: str | None
    server_mode: str
    headers: DefaultType | Mapping[str, str]
    connections_per_node: DefaultType | int
    http_compress: DefaultType | bool
    verify_certs: DefaultType | bool
    ca_certs: DefaultType | str
    client_cert: DefaultType | str
    client_key: DefaultType | str
    ssl_assert_hostname: DefaultType | str
    ssl_assert_fingerprint: DefaultType | str
    ssl_version: DefaultType | int
    ssl_context: DefaultType | SSLContext
    ssl_show_warn: DefaultType | bool
    transport_class: type[AsyncTransport]
    request_timeout: DefaultType | float | None
    node_class: DefaultType | str | type[BaseNode]
    node_pool_class: DefaultType | type[NodePool]
    randomize_nodes_in_pool: DefaultType | bool
    node_selector_class: DefaultType | type[NodeSelector]
    dead_node_backoff_factor: DefaultType | float
    max_dead_node_backoff: DefaultType | float
    serializer: Serializer | None
    serializers: DefaultType | Mapping[str, Serializer]
    default_mimetype: str
    max_retries: DefaultType | int
    retry_on_status: DefaultType | int | Collection[int]
    retry_on_timeout: DefaultType | bool
    retry_backoff_base: DefaultType | float
    retry_backoff_cap: DefaultType | float
    sniff_on_start: DefaultType | bool
    sniff_before_requests: DefaultType | bool
    sniff_on_node_failure: DefaultType | bool
    sniff_timeout: DefaultType | float | None
    min_delay_between_sniffing: DefaultType | float | None
    sniffed_node_callback: (
        Callable[[dict[str, Any], NodeConfig], NodeConfig | None] | None
    )
    meta_header: DefaultType | bool
    http_auth: object
