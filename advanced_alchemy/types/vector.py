
from typing import TYPE_CHECKING, Any, Optional

from sqlalchemy import Float, literal
from sqlalchemy.engine import Dialect
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.sql.expression import ColumnElement
from sqlalchemy.sql.visitors import InternalTraversal
from sqlalchemy.types import JSON, TypeDecorator, TypeEngine

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sqlalchemy.sql.compiler import SQLCompiler

__all__ = ("Vector",)

_PGVECTOR_OPERATORS = {"cosine": "<=>", "l2": "<->", "l1": "<+>", "inner_product": "<#>"}
_ORACLE_METRICS = {"cosine": "COSINE", "l2": "EUCLIDEAN", "l1": "MANHATTAN", "inner_product": "DOT"}


class Vector(TypeDecorator[list[float]]):

    impl = JSON
    cache_ok = True

    @property
    def python_type(self) -> type[list[float]]:
        pass

    def __init__(self, dim: int, *, storage_format: str = "FLOAT32") -> None:
        super().__init__()
        self.dim = dim
        self.storage_format = storage_format

    def load_dialect_impl(self, dialect: Dialect) -> TypeEngine[Any]:
        pass

    def process_result_value(self, value: Any, dialect: Dialect) -> Optional[list[float]]:
        pass

    class Comparator(TypeDecorator.Comparator[list[float]]):

        def _distance(self, other: "Sequence[float]", metric: str) -> "_VectorDistance":
            pass

        def cosine_distance(self, other: "Sequence[float]") -> "_VectorDistance":
            pass

        def l2_distance(self, other: "Sequence[float]") -> "_VectorDistance":
            pass

        def l1_distance(self, other: "Sequence[float]") -> "_VectorDistance":
            pass

        def max_inner_product(self, other: "Sequence[float]") -> "_VectorDistance":
            pass

    comparator_factory = Comparator  # pyright: ignore[reportIncompatibleMethodOverride,reportAssignmentType]


class _VectorDistance(ColumnElement[float]):

    _traverse_internals = [
        ("left", InternalTraversal.dp_clauseelement),
        ("right", InternalTraversal.dp_clauseelement),
        ("metric", InternalTraversal.dp_string),
    ]

    def __init__(self, left: "ColumnElement[Any]", right: "ColumnElement[Any]", metric: str) -> None:
        self.left = left
        self.right = right
        self.metric = metric
        self.type = Float()


@compiles(_VectorDistance)
def compile_vector_distance(element: _VectorDistance, compiler: "SQLCompiler", **kw: Any) -> str:
    pass


@compiles(_VectorDistance, "postgresql")
@compiles(_VectorDistance, "cockroachdb")
def compile_vector_distance_pgvector(element: _VectorDistance, compiler: "SQLCompiler", **kw: Any) -> str:
    pass


@compiles(_VectorDistance, "oracle")
def compile_vector_distance_oracle(element: _VectorDistance, compiler: "SQLCompiler", **kw: Any) -> str:
    pass
