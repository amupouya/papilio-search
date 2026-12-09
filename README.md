<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/amupouya/papilio-search/main/assets/logo-dark.webp">
    <img src="https://raw.githubusercontent.com/amupouya/papilio-search/main/assets/logo-light.webp" width="540" alt="Papilio Search">
  </picture>
  <h1>Papilio Search</h1>
  <p>Typed async search for modular Python applications, powered by Elasticsearch and Typesense.</p>
  <p>Powered by <a href="https://www.elastic.co/elasticsearch">Elasticsearch</a> and <a href="https://typesense.org/">Typesense</a>, with optional <a href="https://dishka.readthedocs.io/">Dishka</a> integration.</p>
  <p>
    <a href="https://github.com/amupouya/papilio-search/blob/main/CHANGELOG.md"><img alt="Repository version 0.1.2" src="https://img.shields.io/badge/version-0.1.2-3455C3"></a>
    <a href="https://pypi.org/project/papilio-search/"><img alt="Published version on PyPI" src="https://img.shields.io/pypi/v/papilio-search?color=3455C3"></a>
    <a href="https://github.com/amupouya/papilio-search/actions/workflows/ci.yml"><img alt="CI status on main" src="https://github.com/amupouya/papilio-search/actions/workflows/ci.yml/badge.svg?branch=main&amp;event=push"></a>
    <a href="https://t.me/papilio_framework"><img alt="Papilio Telegram channel" src="https://img.shields.io/badge/Telegram-Papilio-26A5E4?logo=telegram&amp;logoColor=white"></a>
    <a href="https://pypi.org/project/papilio-search/"><img alt="Python 3.11–3.14" src="https://img.shields.io/badge/Python-3.11%E2%80%933.14-3776AB?logo=python&amp;logoColor=white"></a>
    <a href="https://github.com/amupouya/papilio-search/blob/main/LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-7C3AED"></a>
  </p>
  <p>
    <a href="https://github.com/amupouya/papilio-search/blob/main/docs/README.md">Documentation</a> ·
    <a href="https://github.com/amupouya/papilio-search/releases">Releases</a> ·
    <a href="https://github.com/amupouya/papilio-search/blob/main/CHANGELOG.md">Changelog</a> ·
    <a href="https://github.com/amupouya/papilio-search/blob/main/README.fa.md">فارسی</a>
  </p>
</div>

Define typed documents and repositories inside your feature modules. Open
the engine at application startup and use its native client when you need
engine-specific operations.

## What you can build

| Integration | What you can build |
| --- | --- |
| [**Elasticsearch**](#run-your-first-elasticsearch-query) | Combine full-text search, structured filters, aggregations and vector search. Index in batches, traverse a snapshot with PIT and evolve mappings with index aliases. |
| [**Typesense**](#build-your-first-typesense-catalog) | Build product or catalog search with autocomplete, filters and facets. Define typed collection fields and import documents with per-item results. |
| **Dishka** | Inject either engine at application scope and register typed repositories in your provider. [Elasticsearch](https://github.com/amupouya/papilio-search/blob/main/docs/elasticsearch.md#dishka) · [Typesense](https://github.com/amupouya/papilio-search/blob/main/docs/typesense.md#dishka) |

## Run your first Elasticsearch query

Install the Elasticsearch extra in a Python 3.11–3.14 environment.

```bash
python -m pip install 'papilio-search[elasticsearch]'
```

For a disposable local node, run Elasticsearch 9.5.7 and wait for the health
endpoint to respond. An existing instance can be selected with
`PAPILIO_ELASTICSEARCH_URL`.

```bash
docker run --rm -d --name papilio-search-es -p 127.0.0.1:9200:9200 \
  -e discovery.type=single-node -e xpack.security.enabled=false \
  -e xpack.ml.enabled=false -e node.store.allow_mmap=false \
  -e 'ES_JAVA_OPTS=-Xms512m -Xmx512m' \
  docker.elastic.co/elasticsearch/elasticsearch:9.5.7
```

Save as `es_catalog.py`. The example creates an index, writes a product and
searches its Persian title with a price filter.

```python
from asyncio import run
from os import getenv
from uuid import uuid4

from papilio_search import elasticsearch as es


class Product(es.Document):
    title: es.M[str] = es.mapped_field(es.field.Text(analyzer="persian"))
    price: es.M[int] = es.mapped_field(es.field.Long())

    class Index:
        name = f"papilio-demo-es-{uuid4().hex}"
        settings = {"number_of_replicas": 0}


class Products(es.Repo[Product]):
    pass


async def main() -> None:
    url = getenv("PAPILIO_ELASTICSEARCH_URL", "http://127.0.0.1:9200")
    async with es.Engine(url) as engine:
        await es.indices.create_missing(engine, Product)
        products = Products(engine)
        try:
            await products.create(
                "p1", Product(title="کیبورد مکانیکی", price=100), refresh=True
            )
            page = await products.search(
                es.match(Product.title, "كيبورد"),
                filters=[es.range_(Product.price, lte=150)],
            )
            for hit in page.hits:
                print(hit.document.title, hit.document.price)
        finally:
            await engine.native.indices.delete(index=Product.index_name())


if __name__ == "__main__":
    run(main())
```

```console
$ python es_catalog.py
کیبورد مکانیکی 100
```

[Compose advanced queries, bulk writes and migrations](https://github.com/amupouya/papilio-search/blob/main/docs/elasticsearch.md)

## Build your first Typesense catalog

Install the Typesense extra.

```bash
python -m pip install 'papilio-search[typesense]'
```

Start a disposable Typesense 30.2 server or set `PAPILIO_TYPESENSE_URL`
and `PAPILIO_TYPESENSE_API_KEY` for an existing instance. The example uses
the local demo key when those variables are absent.

```bash
docker run --rm -d --name papilio-search-typesense -p 127.0.0.1:8108:8108 \
  --tmpfs /data typesense/typesense:30.2 --data-dir /data --api-key papilio-demo-key
```

Save as `typesense_catalog.py`. The example imports two products, checks
each import outcome and uses a Persian prefix query with a brand facet.

```python
from asyncio import run
from os import getenv
from uuid import uuid4

from papilio_search import typesense as ts


class Product(ts.Document, closed=True):
    title: str
    brand: ts.FacetText
    price: int


class Products(ts.Repo[Product]):
    collection = f"papilio-demo-ts-{uuid4().hex}"


async def main() -> None:
    url = getenv("PAPILIO_TYPESENSE_URL", "http://127.0.0.1:8108")
    key = getenv("PAPILIO_TYPESENSE_API_KEY", "papilio-demo-key")
    async with ts.Engine(url, api_key=key) as engine:
        await ts.collections.create_missing(engine, Products, locale="fa")
        products = Products(engine)
        try:
            async for item in products.import_many(
                [
                    Product(id="p1", title="کیبورد مکانیکی", brand="آلفا", price=100),
                    Product(id="p2", title="ماوس بی‌سیم", brand="بتا", price=80),
                ]
            ):
                if not item.success:
                    raise RuntimeError(item.error)
            result = await products.search(
                q="کیبو", query_by="title", filter_by="price:<=150", facet_by="brand"
            )
            for hit in result.get("hits", []):
                print(hit["document"]["title"], hit["document"]["price"])
        finally:
            await products.native.delete()


if __name__ == "__main__":
    run(main())
```

```console
$ python typesense_catalog.py
کیبورد مکانیکی 100
```

[Define collections, import documents and switch collection aliases](https://github.com/amupouya/papilio-search/blob/main/docs/typesense.md)

Stop the demo containers you started when finished.

```bash
docker stop papilio-search-es
docker stop papilio-search-typesense
```

## Papilio ecosystem

| Project | Use it for |
| --- | --- |
| [Papilio API](https://github.com/amupouya/papilio-api) | Typed HTTP APIs with FastAPI and Litestar. |
| [Papilio DB](https://github.com/amupouya/papilio-db) | Relational databases, typed repositories and schema migrations. |
| [Papilio Tasks](https://github.com/amupouya/papilio-tasks) | Background jobs, scheduled work and events. |
| [Papilio Tools](https://github.com/amupouya/papilio-tools) | Discovery, typed file I/O, settings, caching and locale tools. |

[Release announcements on Telegram](https://t.me/papilio_framework)

## License

Papilio Search is distributed under the [MIT license](https://github.com/amupouya/papilio-search/blob/main/LICENSE).

[Contributing](https://github.com/amupouya/papilio-search/blob/main/CONTRIBUTING.md)
