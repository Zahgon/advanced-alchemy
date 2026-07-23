from typing import Any

from sqlalchemy.engine import Dialect
from sqlalchemy.types import Boolean, TypeDecorator, TypeEngine

__all__ = ("Bool",)


_ORACLE_NATIVE_BOOLEAN_MIN_VERSION = 23


class _OracleAwareBoolean(TypeDecorator[bool]):

    impl = Boolean
    cache_ok = True

    @property
    def python_type(self) -> type[bool]:
        pass

    def load_dialect_impl(self, dialect: Dialect) -> TypeEngine[Any]:
        pass


Bool = _OracleAwareBoolean
