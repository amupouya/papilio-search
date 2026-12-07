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

## Publishing

The workflow uses a PyPI Trusted Publisher for `amupouya/papilio-search`
with workflow `ci.yml` and GitHub environment `pypi`. The first
publication uses a pending publisher in the maintainer's PyPI account.
[PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)

Update the manifest and changelog for the approved release. Push the release
commit and verify CI on `main`. Push the matching version tag and dispatch
the workflow on that tag.

```bash
gh workflow run ci.yml --ref v0.1.0 -f publish=true
```

The workflow extracts the release notes from the source distribution and
runs the installed-wheel matrix and live checks on both engines. It uploads
the verified distributions to PyPI and attaches them to the GitHub release.

Papilio Relay announces the GitHub release using the repository's
`TELEGRAM_BOT_TOKEN` secret and `TELEGRAM_CHANNEL` and
`PAPILIO_RELAY_PROJECTS` variables.
