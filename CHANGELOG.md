# Changelog

## 0.1.2

- Re-export native SDK exceptions from `papilio_search.elasticsearch.exceptions`
  and `papilio_search.typesense.exceptions` without changing their behavior.

## 0.1.1

- Expose native Elasticsearch client options through the async engine and Dishka provider.

## 0.1.0

The first public release of Papilio Search brings async, typed search to modular Python applications.

- Elasticsearch supports typed repositories, native search and aggregations, vector search, streaming bulk writes, point-in-time traversal, and index migrations.
- Typesense provides typed collection schemas, autocomplete, filters and facets, bulk imports with per-document results, and alias rollout.
- Both engines have optional Dishka providers. Choose a backend when installing and keep document definitions with the features that use them.

**Elasticsearch**

```bash
python -m pip install 'papilio-search[elasticsearch]'
```

**Typesense**

```bash
python -m pip install 'papilio-search[typesense]'
```

Requires Python 3.11–3.14. Released under the MIT license by [Pouya](https://github.com/amupouya).

## 0.1.0.dev1

- Set up the independently installable `papilio-search` distribution and typed
  `papilio_search` package for Python 3.11 through 3.14.
- Set up strict typing, distribution builds, and installed-wheel CI.
- Add the optional Elasticsearch engine, typed document repositories,
  field-based updates, search pages, and APP-scoped Dishka integration.
- Add repository-bound native search statements and phrase, prefix,
  terms, existence, and range query shortcuts.
- Preserve write versions, refresh flags, shard counts, search timing,
  and hit sort values in typed Elasticsearch results.
- Add typed multi-get, streaming bulk writes, upserts, optimistic
  concurrency, and structured Elasticsearch errors.
- Keep search hits typed through aliases and provide managed PIT traversal,
  counts, and by-query writes.
- Add optional document discovery and explicit index creation, mapping
  plans, reindexing, and alias switching.
- Add an independent Typesense integration with an async engine, typed
  collection schemas, document repositories and imports, and optional Dishka.
