from importlib.metadata import distribution
from importlib.resources import files

import papilio_search


def test_installed_package_includes_typing_marker() -> None:
    assert distribution("papilio-search").metadata["Name"] == "papilio-search"
    assert files(papilio_search).joinpath("py.typed").is_file()
