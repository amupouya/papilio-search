from collections.abc import AsyncIterable, AsyncIterator, Iterable, Mapping
from dataclasses import dataclass
from itertools import islice
from typing import Literal, cast

from typesense.async_.documents import AsyncDocuments
from typesense.types.document import DocumentImportParametersReturnId, DocumentSchema

Action = Literal["create", "upsert", "update", "emplace"]
DirtyValues = Literal["reject", "drop", "coerce_or_reject", "coerce_or_drop"]
ImportSource = Iterable[Mapping[str, object]] | AsyncIterable[Mapping[str, object]]


@dataclass(frozen=True, slots=True)
class ImportItem:
    position: int
    success: bool
    id: str | None
    code: int | None = None
    error: str | None = None


async def _batches(
    documents: ImportSource, size: int
) -> AsyncIterator[list[Mapping[str, object]]]:
    batch: list[Mapping[str, object]] = []
    if isinstance(documents, AsyncIterable):
        async for document in documents:
            batch.append(document)
            if len(batch) == size:
                yield batch
                batch = []
    else:
        iterator = iter(documents)
        while chunk := list(islice(iterator, size)):
            yield chunk
    if batch:
        yield batch


async def import_documents(
    target: AsyncDocuments[DocumentSchema],
    documents: ImportSource,
    *,
    action: Action,
    chunk_size: int,
    dirty_values: DirtyValues | None,
) -> AsyncIterator[ImportItem]:
    if chunk_size <= 0:
        raise ValueError("The import chunk size must be positive.")
    options = DocumentImportParametersReturnId(action=action, return_id=True)
    if dirty_values is not None:
        options["dirty_values"] = dirty_values

    position = 0
    async for batch in _batches(documents, chunk_size):
        response = await target.import_(cast(list[DocumentSchema], batch), options)
        if len(response) != len(batch):
            raise RuntimeError("Typesense returned the wrong number of import results.")
        for source, item in zip(batch, response, strict=True):
            if item["success"] is True:
                yield ImportItem(position, True, item["id"])
            else:
                source_id = source.get("id")
                id = source_id if isinstance(source_id, str) else None
                yield ImportItem(position, False, id, item["code"], item["error"])
            position += 1
