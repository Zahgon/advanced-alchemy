from contextlib import contextmanager
from typing import TYPE_CHECKING, Any, Optional, Union

from sqlalchemy import ColumnElement, select
from sqlalchemy.orm import declarative_mixin
from typing_extensions import Self

from advanced_alchemy.exceptions import wrap_sqlalchemy_exception

if TYPE_CHECKING:
    from collections.abc import Generator, Hashable

    from sqlalchemy import Select
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.ext.asyncio.scoping import async_scoped_session
    from sqlalchemy.orm import Session
    from sqlalchemy.orm.scoping import scoped_session

__all__ = ("UniqueMixin",)


@declarative_mixin
class UniqueMixin:

    @classmethod
    @contextmanager
    def _prevent_autoflush(
        cls,
        session: "Union[AsyncSession, async_scoped_session[AsyncSession], Session, scoped_session[Session]]",
    ) -> "Generator[None, None, None]":
        pass

    @classmethod
    def _check_uniqueness(
        cls,
        cache: "Optional[dict[tuple[type[Self], Hashable], Self]]",
        session: "Union[AsyncSession, async_scoped_session[AsyncSession], Session, scoped_session[Session]]",
        key: "tuple[type[Self], Hashable]",
        *args: Any,
        **kwargs: Any,
    ) -> "tuple[dict[tuple[type[Self], Hashable], Self], Select[tuple[Self]], Optional[Self]]":
        pass

    @classmethod
    async def as_unique_async(
        cls,
        session: "Union[AsyncSession, async_scoped_session[AsyncSession]]",
        *args: Any,
        **kwargs: Any,
    ) -> Self:
        pass

    @classmethod
    def as_unique_sync(
        cls,
        session: "Union[Session, scoped_session[Session]]",
        *args: Any,
        **kwargs: Any,
    ) -> Self:
        pass

    @classmethod
    def unique_hash(cls, *args: Any, **kwargs: Any) -> "Hashable":
        pass

    @classmethod
    def unique_filter(cls, *args: Any, **kwargs: Any) -> "ColumnElement[bool]":
        pass
