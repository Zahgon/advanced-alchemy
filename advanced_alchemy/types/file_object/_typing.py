
from typing import Any, Protocol, TypeVar, runtime_checkable

CoreSchemaT = TypeVar("CoreSchemaT")

try:
    from pydantic import GetCoreSchemaHandler  # pyright: ignore
    from pydantic_core import core_schema  # pyright: ignore

    PYDANTIC_INSTALLED = True

except ImportError:
    PYDANTIC_INSTALLED = False  # pyright: ignore

    @runtime_checkable
    class GetCoreSchemaHandler(Protocol):  # type: ignore[no-redef]

        def __call__(self, source_type: Any) -> Any: ...

        def __getattr__(self, item: str) -> Any:  # Allow arbitrary attribute access
            return Any

    class CoreSchemaModulePlaceholder:

        CoreSchema = Any  # Placeholder for the CoreSchema type itself

        def __getattr__(self, name: str) -> Any:
            """Return a dummy function/type for any requested attribute."""

            def dummy_schema_func(*args: Any, **kwargs: Any) -> Any:  # noqa: ARG001
                pass

            return dummy_schema_func

    core_schema = CoreSchemaModulePlaceholder()  # type: ignore[assignment]

__all__ = ("GetCoreSchemaHandler", "core_schema")
