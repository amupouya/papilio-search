from types import ModuleType

from .._document import Document


def from_module(module: ModuleType, /) -> tuple[type[Document], ...]:
    """Select the public document declarations in one module."""
    from papilio_tools.discovery import classes

    return tuple(classes(module, Document))


def discover(
    package: ModuleType, /, *, name: str = "documents"
) -> tuple[type[Document], ...]:
    """Find document declarations in modules with the given name."""
    from papilio_tools.discovery import from_path, load_module

    modules = from_path(package)
    return tuple(
        document
        for module in modules
        if module.rsplit(".", 1)[-1] == name
        for document in from_module(load_module(module))
    )
