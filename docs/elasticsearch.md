# Elasticsearch

Install the integration with
`python -m pip install 'papilio-search[elasticsearch]'`. The example works with
Elasticsearch 9.5.

## Declare a document and repository

```python
from papilio_search import elasticsearch as es


class Product(es.Document):
    title: es.M[str] = es.mapped_field(es.field.Text(analyzer="persian"))
    active: es.M[bool] = es.mapped_field(default=True)

    class Index:
        name = "products"


class Products(es.Repo[Product]):
    pass
```

Open an engine at application setup and build a repository from it. The model
and index are bound once. A URL opens an owned async client. Pass an existing
client to borrow it. Use `engine.native` for direct native operations such as
index deployment, aggregations, and engine-specific queries.

Options such as `request_timeout` and `max_retries` keep their native names
and types. For example, use `es.Engine(url, request_timeout=5.0, max_retries=2)`.
Use `es.ClientOptions` to type a dictionary shared with the Dishka provider.

The following example initializes the mapping on a disposable index through
the [native DSL](https://www.elastic.co/docs/reference/elasticsearch/clients/python/dsl_how_to_guides).
In a deployed application, provision the index before serving requests.

```python
async def search_products(url: str) -> list[str]:
    async with es.Engine(url) as engine:
        await Product.init(using=engine.native)
        products = Products(engine)

        await products.create("p-42", Product(title="کیبورد"), refresh="wait_for")
        page = await products.search(
            es.match(Product.title, "كيبورد"),
            filters=[es.term(Product.active, True)],
            limit=20,
        )
        await products.update_by_id("p-42", es.set_(Product.active, False))
        return [hit.document.title for hit in page.hits]
```

The example returns `["کیبورد"]`. The built-in Persian analyzer matches
Persian and Arabic letter variants. The native `refresh="wait_for"` option
makes the write visible to the following search.

## Document operations

| Operation | Outcome |
| --- | --- |
| `get_by_id` | Returns a typed document or `None` if that ID is absent. A missing index raises Elasticsearch's `NotFoundError`. |
| `create` | Writes a new ID and raises Elasticsearch's `ConflictError` on a duplicate. |
| `put` | Writes the full document at the supplied ID. |
| `update_by_id` | Applies explicit assignments to top-level fields while preserving omitted fields and explicit `None`. |
| `upsert_by_id` | Uses the supplied document for a new ID and the supplied assignments for an existing ID. |
| `delete_by_id` | Returns the outcome, including `not_found` if the index exists and the ID is absent. |

`WriteResult` includes the native outcome, ID, index, version, sequence
number, primary term, forced-refresh flag, and shard counts when returned.
Error responses propagate as native Elasticsearch exceptions.

`Page` includes typed hits, the total and its relation, `took_ms`,
`max_score`, timeout and early-termination flags, and shard counts.
Each `Hit` exposes its concrete index, score, and the sort values when
the request defines a sort. `ShardStats` exposes `total`, `successful`,
`failed`, and `skipped`. Optional metadata that Elasticsearch omits is
`None`. Elasticsearch can omit scores when sorting by a field.

```python
page = await products.search(sort=[Product.active])
for hit in page.hits:
    print(hit.index, hit.id, hit.sort)
print(page.took_ms, page.shards)
```

### Handle request errors

Catch native Elasticsearch exceptions from
`papilio_search.elasticsearch.exceptions`. These are the SDK's original
classes, so repository and direct client calls use the same exception
types and preserve the original response.

```python
from papilio_search.elasticsearch.exceptions import ConflictError

try:
    await products.create("p-42", Product(title="کیبورد"))
except ConflictError as exc:
    print(exc.status_code, exc.body)
```

`ApiError` exposes the HTTP status, response body, and metadata. Failures
without an API response use the separate `TransportError` hierarchy.

### Batch reads and writes

`get_by_ids()` performs one native multi-get. It returns one `ReadItem`
for every position, including repeated and missing IDs. A missing document
has `document=None` and `error=None`. An item failure has an `ErrorInfo`.

```python
items = await products.get_by_ids(["p-1", "missing", "p-1"])

async for item in products.create_many(
    [es.Write("p-2", Product(title="کیبورد")), es.Write("p-3", Product(title="موس"))],
    refresh="wait_for",
):
    print(item.id, item.status, item.result, item.error)
```

`create_many`, `put_many`, `update_many`, `update_by_ids`, `upsert_many`, and
`delete_by_ids` accept a synchronous or asynchronous iterable and yield one
`BulkItem` per action in input order. The native helper sends bounded chunks. Consume the async
iterator to run the operation and receive each outcome. Writes that have
already succeeded are retained if later items fail or consumption stops.
Whole-request and transport failures raise native exceptions. The helper
uses the native client's transport retry policy and leaves per-item retries
disabled. A missing delete has a `WriteResult` of `not_found` and no item
error even when its HTTP status is `404`.

Use `es.Patch(id, (es.set_(Product.active, False),))` for a per-document
patch, or pass assignments directly to `update_by_ids(ids, *changes)` for
the same patch on several IDs. `es.Upsert(id, document, changes)` separates
insert values from partial updates. Single `put`, `update_by_id`, and
`delete_by_id` accept `if_seq_no` and `if_primary_term` together for
optimistic concurrency. `es.error(exc)` exposes the structured details of
a native Elasticsearch exception.

## Build a full search request

Use `Repo.search(query)` for a typed page of documents. The shortcuts
`match`, `phrase`, `term`, `terms`, `range_`, `exists`, and `prefix`
build native clauses. Combine them with `es.query.Bool` or pass any native
query object.

Use `Repo.stmt()` when a request needs aggregations, highlights, or other
options from the Elasticsearch DSL. It builds a fresh statement using the
repository's client, model, and index. Executing it returns the native
response with typed document hits and full request metadata.

```python
stmt = products.stmt().query(es.match(Product.title, "کیبورد"))
stmt = stmt.highlight(Product.title)
stmt.aggs.bucket("by_brand", es.aggs.Terms(field=Product.brand))
response = await stmt.execute()
```

This example assumes the document has a mapped `brand` keyword field.

The same statement accepts composed native queries. For a `description`
text field, combine fuzzy matching across fields with an exact filter.

```python
clause = es.query.Bool(
    must=[
        es.query.MultiMatch(
            query="keyboard",
            fields=[str(Product.title), str(Product.description)],
            fuzziness="AUTO",
        ),
    ],
    filter=[es.term(Product.active, True)],
)
response = await products.stmt().query(clause).highlight(Product.title).execute()
```

Use field names in `MultiMatch.fields`. With Elasticsearch Python client
9.5.1, the native DSL passes list entries through, so use `str()` to get
the name from a model field. Native statements also support nested queries,
custom scoring, vector search, suggestions, and point-in-time traversal.

### Count, traverse, or change matching documents

`count(query)` returns the count for a native query. Use `iterate()` to
consume typed hits across a point-in-time snapshot. The context owns and
closes the PIT, including on early exit, cancellation, or error.

```python
clause = es.match(Product.title, "کیبورد")
stmt = products.stmt().query(clause)
async with products.iterate(stmt, size=500) as hits:
    async for hit in hits:
        print(hit.index, hit.document.title)
```

`update_by_query(query, *changes)` sets the supplied top-level fields and
`delete_by_query(query)` deletes the matching documents. Both require an
explicit query and return `ByQueryResult` with counts, conflicts, and item
failures, including when Elasticsearch aborts after processing some items.
Use the native client for scripted updates with custom behavior and for
submitting work as an Elasticsearch task.

## Deploy and evolve indices

Run index deployment explicitly with the application's engine. The
`indices` module uses native settings, mappings, and aliases declared by
the document. To select documents explicitly, pass their classes directly.

```python
created = await es.indices.create_missing(engine, Product)
change = await es.indices.plan(engine, Product)
if change.status == "additive":
    await es.indices.apply(engine, change)
```

`create_missing` reports created and existing targets and detects duplicate
declarations before the first request. `plan` is read-only and compares
declared mapping fields with the server. It reports `missing`, `unchanged`,
`additive`, or `reindex`. Additive field changes can be applied directly.
Changes to existing mapping options are reported for review or reindexing.
Other index settings and cluster policies remain accessible through the
native client.

For automatic selection, install `.[elasticsearch-discovery]`. Pass an
imported Python package to `es.indices.discover(package, name="documents")`
to select declarations from its matching modules. `from_module(module)`
selects declarations defined in one module. Discovery runs during setup or
deployment.

For a versioned index, create the destination with
`indices.create(engine, Product, name="products-v2")`. Then call
`indices.reindex(engine, "products-v1", "products-v2", refresh=True)` and
check the result. `reindex` only creates destination documents and reports
existing IDs as conflicts. After coordinating writes and verifying the
destination, call `indices.switch_alias(engine, "products", "products-v1",
"products-v2")`. It preserves the alias filter and routing and switches the
write target with one native alias update.

## Dishka

Install the optional integration with
`python -m pip install 'papilio-search[elasticsearch-dishka]'`. The provider manages the
engine at application scope. A service can receive its repository as an
ordinary constructor dependency.

```python
from dishka import Provider, Scope, make_async_container

from papilio_search.elasticsearch.dishka import EngineProvider


async def find_product(url: str, product_id: str) -> Product | None:
    services = Provider(scope=Scope.APP)
    services.provide(Products)
    container = make_async_container(EngineProvider(url), services)

    try:
        products = await container.get(Products)
        return await products.get_by_id(product_id)
    finally:
        await container.close()
```
