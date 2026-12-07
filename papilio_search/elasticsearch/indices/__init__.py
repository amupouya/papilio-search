"""Plan and deploy Elasticsearch indices outside repository operations."""

from ._deployment import CreateResult, create, create_missing, reindex, switch_alias
from ._discovery import discover, from_module
from ._plan import MappingPlan, apply, plan

__all__ = [
    "CreateResult",
    "MappingPlan",
    "apply",
    "create",
    "create_missing",
    "discover",
    "from_module",
    "plan",
    "reindex",
    "switch_alias",
]
