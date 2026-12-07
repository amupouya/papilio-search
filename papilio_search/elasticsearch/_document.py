from typing import cast

from elasticsearch.dsl import AsyncDocument, AsyncIndex


class Document(AsyncDocument):
    """A native asynchronous document with a repository index binding."""

    @classmethod
    def index_name(cls) -> str:
        """Return the Elasticsearch index or alias declared by this model."""
        name = cls._default_index()
        if not name:
            raise ValueError(f"{cls.__name__} requires an Index.name.")
        return name

    @classmethod
    def index_definition(cls) -> dict[str, object]:
        """Return the native settings, mappings, and aliases for this document."""
        index = cast(AsyncIndex, vars(cls)["_index"])
        return index.to_dict()
