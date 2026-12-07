from collections.abc import AsyncIterator, Mapping
from typing import ClassVar, Generic, TypeVar, Unpack, cast, get_args, get_origin

from typesense.async_.collection import AsyncCollection
from typesense.async_.document import AsyncDocument
from typesense.types.document import DocumentSchema, SearchParameters
from typing_extensions import get_original_bases, is_typeddict

from ._engine import Engine
from ._import import Action, DirtyValues, ImportItem, ImportSource, import_documents
from ._results import SearchResult

T = TypeVar("T", bound=Mapping[str, object])


class Repo(Generic[T]):
    """Bind one document model and one Typesense collection."""

    model: ClassVar[type[Mapping[str, object]]]
    collection: ClassVar[str]

    def __init_subclass__(cls) -> None:
        super().__init_subclass__()
        for base in get_original_bases(cls):
            origin: object = get_origin(base)
            if not isinstance(origin, type) or not issubclass(origin, Repo):
                continue
            arguments: tuple[object, ...] = get_args(base)
            if len(arguments) == 1 and is_typeddict(arguments[0]):
                cls.model = cast(type[Mapping[str, object]], arguments[0])
                break

    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self._native = engine.native.collections[self.collection]

    @property
    def native(self) -> AsyncCollection[DocumentSchema]:
        """Return the SDK collection for projections and other native operations."""
        return self._native

    async def create(self, document: T, /) -> T:
        result = await self._native.documents.create(cast(DocumentSchema, document))
        return cast(T, result)

    async def upsert(self, document: T, /) -> T:
        result = await self._native.documents.upsert(cast(DocumentSchema, document))
        return cast(T, result)

    async def get_by_id(self, id: str, /) -> T:
        """Retrieve a full document or propagate the native not-found error."""
        result = await self._document(id).retrieve()
        return cast(T, result)

    async def update_by_id(self, id: str, changes: Mapping[str, object], /) -> T:
        """Apply a partial document update and return the updated document."""
        result = await self._document(id).update(cast(DocumentSchema, changes))
        return cast(T, result)

    async def delete_by_id(self, id: str, /) -> T:
        result = await self._document(id).delete()
        return cast(T, result)

    def _document(self, id: str) -> AsyncDocument[DocumentSchema]:
        return AsyncDocument(self._native.api_call, self.collection, id)

    async def search(self, **parameters: Unpack[SearchParameters]) -> SearchResult[T]:
        """Search the collection and retain native hit and facet metadata."""
        if parameters.get("include_fields") or parameters.get("exclude_fields"):
            raise ValueError("Use native.documents.search() for a field projection.")
        result = await self._native.documents.search(parameters)
        return cast(SearchResult[T], result)

    def import_many(
        self,
        documents: ImportSource,
        /,
        *,
        action: Action = "create",
        chunk_size: int = 500,
        dirty_values: DirtyValues | None = None,
    ) -> AsyncIterator[ImportItem]:
        """Import bounded chunks and yield an outcome for each input position."""
        return import_documents(
            self._native.documents,
            documents,
            action=action,
            chunk_size=chunk_size,
            dirty_values=dirty_values,
        )
