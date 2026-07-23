
from typing import Any

from advanced_alchemy.typing import NUMPY_INSTALLED



def is_numpy_array_stub(value: Any) -> bool:  # pragma: no cover
    pass


def arrays_equal_stub(a: Any, b: Any) -> bool:
    pass


try:
    import numpy as np  # type: ignore[import-not-found,unused-ignore] # pyright: ignore[reportMissingImports]

    def is_numpy_array_real(value: Any) -> bool:
        pass

    def arrays_equal_real(a: Any, b: Any) -> bool:
        pass

    is_numpy_array = is_numpy_array_real
    arrays_equal = arrays_equal_real

except ImportError:  # pragma: no cover
    is_numpy_array = is_numpy_array_stub
    arrays_equal = arrays_equal_stub


__all__ = (
    "NUMPY_INSTALLED",
    "arrays_equal",
    "arrays_equal_stub",
    "is_numpy_array",
    "is_numpy_array_stub",
)
