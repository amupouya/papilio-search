import pytest

pytest.importorskip("typesense")

from typesense import exceptions as native  # noqa: E402

from papilio_search import typesense as ts  # noqa: E402
from papilio_search.typesense import exceptions  # noqa: E402


def test_exception_exports_are_the_native_classes() -> None:
    assert ts.exceptions is exceptions
    for name in exceptions.__all__:
        assert getattr(exceptions, name) is getattr(native, name)
