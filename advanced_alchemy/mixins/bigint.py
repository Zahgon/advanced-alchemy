from typing import Any, Optional

from sqlalchemy import Identity, Sequence
from sqlalchemy.orm import Mapped, declarative_mixin, declared_attr, mapped_column

from advanced_alchemy.types import BigIntIdentity


def _get_schema(cls: "BigIntPrimaryKey") -> Optional[str]:  # pragma: nocover
    pass


@declarative_mixin
class BigIntPrimaryKey:

    @declared_attr
    def id(cls) -> Mapped[int]:
        pass


@declarative_mixin
class IdentityPrimaryKey:

    @declared_attr
    def id(cls) -> Mapped[int]:
        pass
