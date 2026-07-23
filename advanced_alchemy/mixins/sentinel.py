from typing import TypedDict

from sqlalchemy.orm import Mapped, MappedAsDataclass, declarative_mixin, declared_attr, mapped_column
from sqlalchemy.sql.schema import _InsertSentinelColumnDefault  # pyright: ignore [reportPrivateUsage]
from typing_extensions import NotRequired


class SentinelKwargs(TypedDict):
    init: NotRequired[bool]


@declarative_mixin
class SentinelMixin:

    __abstract__ = True
    _sentinel_kwargs: SentinelKwargs = {}

    def __init_subclass__(cls) -> None:
        super().__init_subclass__()
        if issubclass(cls, MappedAsDataclass):
            cls._sentinel_kwargs["init"] = False

    @declared_attr
    def _sentinel(cls) -> Mapped[int]:
        pass
