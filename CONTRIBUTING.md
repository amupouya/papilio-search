# Contributing to Papilio Search

Use Python 3.11 through 3.14 and pip 25.1 or later. Set up an isolated
contributor environment from the repository root.

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade 'pip>=25.1'
python -m pip install --group dev -e '.[elasticsearch-dishka,typesense-dishka]'
python -m ruff check .
python -m ruff format --check .
python -m pyright --pythonpath "$(command -v python)"
python -m pytest
```

Start an integration change with a caller example, the native operation it
uses, and the behavior to verify. Use disposable search instances for live
integration tests. Install the wheel outside the checkout when checking
public imports, metadata, or optional dependencies.

```bash
python -m build
python -m twine check --strict dist/*
```

CI builds the wheel from the source distribution and then tests the installed
wheel on each supported Python version.

Set `PAPILIO_TEST_ELASTICSEARCH_URL` to a disposable Elasticsearch 9.5 server
to run the live repository test. It creates and removes its own index.

Set `PAPILIO_TEST_TYPESENSE_URL` and `PAPILIO_TEST_TYPESENSE_API_KEY` to run
the catalog test against a disposable Typesense 30.2 server. It creates
and removes its own collection.
