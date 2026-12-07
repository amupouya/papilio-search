<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.webp">
    <img src="assets/logo-light.webp" width="540" alt="Papilio Search">
  </picture>
  <h1>Papilio Search</h1>
  <p>Typed search integrations for modular Python applications.</p>
  <p>
    <a href="docs/README.md">Documentation</a> ·
    <a href="CONTRIBUTING.md">Contributing</a> ·
    <a href="LICENSE">MIT</a> ·
    <a href="README.fa.md">فارسی</a>
  </p>
</div>

## Development preview

Papilio Search `0.1.0.dev1` is the package foundation for Python 3.11–3.14.
It includes [typed Elasticsearch repositories](docs/elasticsearch.md) with optional Dishka injection.

From the checkout, install the package in a virtual environment.

```bash
python -m pip install .
python -I -c 'from importlib.metadata import version; import papilio_search; print(version("papilio-search"))'
```

This prints `0.1.0.dev1`. See [Contributing](CONTRIBUTING.md) for build and
verification commands.
