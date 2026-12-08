# Typesense

Install the integration with `python -m pip install 'papilio-search[typesense]'`.
The examples use the official async client with Typesense 30.2.

## Declare a collection

```python
from papilio_search import typesense as ts


class Product(ts.Document, closed=True):
    title: str
    brand: ts.FacetText
    price: int
    stock: ts.Int32


class Products(ts.Repo[Product]):
    collection = "products"
```

The same field declarations define the shape of the document and its
collection schema. A document can supply a string `id` or let Typesense
generate one. Declare ordinary fields with `str`, `int`, `float`, `bool`,
and lists of those types. Plain integers use `int64`. Mark omitted fields
with `NotRequired`.

| Use case | Ready-made types |
| --- | --- |
| Text and arrays | `Text`, `TextArray`, `FacetText`, `InfixText`, `SortText`, `StringOrArray` |
| Numbers and flags | `Int32`, `Int32Array`, `Int64`, `Int64Array`, `Float`, `FloatArray`, `Bool`, `BoolArray` |
| Geography | `GeoPoint`, `GeoPoints`, `GeoPolygon` |
| Other native fields | `Object`, `ObjectArray`, `Auto`, `Image` |

`ts.collections.schema(Products, locale="fa")` builds the native
definition. Set `locale=` to any Typesense-supported locale for the text
fields. Use `extra_fields` for explicit native schema entries such as
wildcards. The deployment helper accepts collection options such as
`default_sorting_field` and `token_separators`.

If the catalog needs Arabic and Persian letter variants to match, normalize
the indexed text and query consistently at the application boundary.
Papilio Tools' `normalize_letters()` is one option for Persian catalogs.

`create_missing` reads the schema from Typesense when the collection
already exists. Building a new schema reads the model's annotations once
for that deployment. Repository search and document operations call the
native client with the supplied values.

A disposable catalog can be created as follows. In an application, run
collection creation during deployment.

```python
async def search_products(url: str, api_key: str) -> list[str]:
    async with ts.Engine(url, api_key=api_key) as engine:
        await ts.collections.create_missing(engine, Products, locale="fa")
        products = Products(engine)
        await products.create(
            Product(id="p1", title="کیبورد مکانیکی", brand="آلفا", price=100, stock=3)
        )
        result = await products.search(
            q="کیبو", query_by="title", filter_by="price:<=150", facet_by="brand"
        )
        return [hit["document"]["title"] for hit in result.get("hits", [])]
```

`Engine` takes a URL and key, a native `ConfigDict`, or a borrowed native
`AsyncClient`. Its async context closes an owned client. When a caller
supplies an HTTPX transport, the caller retains ownership. Advanced
operations remain available through `engine.native` and `products.native`.

## Documents and imports

`create` and `upsert` take a typed document and return the stored document.
`get_by_id`, `update_by_id`, and `delete_by_id` return document data.
A partial update takes only the fields to change.

Catch the official SDK exceptions from
`papilio_search.typesense.exceptions`. HTTP errors keep the SDK's exception
class, status code, and server message. Network errors from the HTTP client
still propagate unchanged.

```python
from papilio_search.typesense.exceptions import ObjectNotFound

try:
    product = await products.get_by_id("p1")
except ObjectNotFound:
    product = None
```

Use URL-safe document IDs such as `p-42`. If you omit the ID, Typesense
provides one. [Document IDs](https://typesense.org/docs/30.2/api/documents.html#index-documents)

```python
updated = await products.update_by_id("p1", {"stock": 8})
async for item in products.import_many(
    [Product(title="ماوس", brand="بتا", price=80, stock=7)],
    action="upsert",
):
    print(item.position, item.id, item.success, item.code, item.error)
```

`import_many` accepts a synchronous or asynchronous iterable and sends
bounded chunks through the native import API. Each outcome is linked to
its input position. The result preserves a generated ID and each
document's error code and message. A whole-request failure raises a
native exception. Earlier successful writes remain stored.

`search` takes the SDK's keyword options and returns the native response
dictionary with typed documents, facets, and highlights. Use
`products.native.documents.search()` for projected results.

## Search across collections

For grouping, sorting, faceting, and vector search within one collection,
pass the native options to `products.search()`. Vector fields require a
`float[]` field with `num_dim` in the collection schema.
[Typesense vector search](https://typesense.org/docs/30.2/api/vector-search.html)

To search the catalog and an existing `brands` collection in one request,
use the async client's `multi_search`. Each result corresponds to a query
in the same order. [Typesense multi-search](https://typesense.org/docs/30.2/api/federated-multi-search.html)

```python
results = await engine.native.multi_search.perform(
    {
        "searches": [
            {"collection": Products.collection, "q": "کیبو", "query_by": "title"},
            {"collection": "brands", "q": "آلف", "query_by": "name"},
        ]
    }
)
```

## Deploy a new collection version

Give application repositories a stable alias. Create a versioned collection
from the new schema, import its documents from the source of truth, and
change the alias after checking the import and validating the new search
behavior. [Typesense aliases](https://typesense.org/docs/30.2/api/collection-alias.html)

```python
from collections.abc import Iterable


class LiveProducts(Products):
    collection = "catalog-live"


class StagedProducts(Products):
    collection = "catalog-v2"


async def deploy(engine: ts.Engine, records: Iterable[Product]) -> None:
    schema = ts.collections.schema(StagedProducts, locale="fa")
    await engine.native.collections.create(schema)
    staged = StagedProducts(engine)
    async for item in staged.import_many(records):
        if not item.success:
            raise RuntimeError(item.error)

    await engine.native.aliases.upsert(
        LiveProducts.collection, {"collection_name": StagedProducts.collection}
    )
```

Use a fresh collection name for each rollout and coordinate writes that
arrive during the import. Keep the previous collection while you verify
the cutover. To read or change a collection schema directly, use the
native collection's `retrieve()` or `update()`.

## Dishka

Install `.[typesense-dishka]` to use the optional application-scoped
provider. The application can register its repository as an ordinary
provider dependency.

```python
from dishka import Provider, Scope, make_async_container

from papilio_search.typesense.dishka import EngineProvider


async def find(url: str, key: str, id: str) -> Product:
    repos = Provider(scope=Scope.APP)
    repos.provide(Products)
    container = make_async_container(EngineProvider(url, api_key=key), repos)
    try:
        products = await container.get(Products)
        return await products.get_by_id(id)
    finally:
        await container.close()
```
