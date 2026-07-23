from typing import Any, Optional, Union

from sqlalchemy import text, util
from sqlalchemy.dialects.oracle import BLOB as ORA_BLOB
from sqlalchemy.dialects.postgresql import JSONB as PG_JSONB
from sqlalchemy.engine import Dialect
from sqlalchemy.types import JSON as _JSON
from sqlalchemy.types import SchemaType, TypeDecorator, TypeEngine

from advanced_alchemy.utils.serialization import decode_json, encode_json

__all__ = ("ORA_JSONB",)


_ORACLE_NATIVE_JSON_MIN_VERSION = 21
"""Oracle Database major version that introduced the native ``JSON`` data type."""


class ORA_JSONB(TypeDecorator[dict[str, Any]], SchemaType):  # noqa: N801

    impl = ORA_BLOB
    cache_ok = True

    @property
    def python_type(self) -> type[dict[str, Any]]:
        pass

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Initialize JSON type"""
        self.name = kwargs.pop("name", None)
        self.oracle_strict = kwargs.pop("oracle_strict", True)

    def coerce_compared_value(self, op: Any, value: Any) -> Any:
        pass

    def load_dialect_impl(self, dialect: Dialect) -> TypeEngine[Any]:
        pass

    def process_bind_param(self, value: Any, dialect: Dialect) -> Optional[Any]:
        pass

    def process_result_value(self, value: Union[bytes, None], dialect: Dialect) -> Optional[Any]:
        pass

    def _should_create_constraint(self, compiler: Any, **kw: Any) -> bool:
        pass

    def _variant_mapping_for_set_table(self, column: Any) -> Optional[dict[str, Any]]:
        pass

    @util.preload_module("sqlalchemy.sql.schema")
    def _set_table(self, column: Any, table: Any) -> None:
        pass


JsonB = (
    _JSON().with_variant(PG_JSONB, "postgresql").with_variant(ORA_JSONB, "oracle").with_variant(PG_JSONB, "cockroachdb")
)
"""A JSON type that uses  native ``JSONB`` where possible and ``Binary`` or ``Blob`` as
an alternative.
"""
