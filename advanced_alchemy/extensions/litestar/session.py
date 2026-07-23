import datetime
from abc import ABC, abstractmethod
from copy import deepcopy
from typing import TYPE_CHECKING, Any, Final, Generic, Optional, TypeVar, Union, cast

from litestar.exceptions import ImproperlyConfiguredException
from litestar.middleware.session.server_side import ServerSideSessionBackend, ServerSideSessionConfig
from sqlalchemy import (
    BooleanClauseList,
    Dialect,
    Index,
    LargeBinary,
    ScalarResult,
    String,
    UniqueConstraint,
    delete,
    func,
    select,
)
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import Mapped, Session, declarative_mixin, declared_attr, mapped_column

from advanced_alchemy.base import UUIDv7Base
from advanced_alchemy.extensions.litestar.plugins.init import (
    SQLAlchemyAsyncConfig,
    SQLAlchemySyncConfig,
)
from advanced_alchemy.operations import OnConflictUpsert
from advanced_alchemy.utils.sync_tools import async_

if TYPE_CHECKING:
    from litestar.stores.base import Store
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.orm.decl_base import _TableArgsType as TableArgsType  # pyright: ignore[reportPrivateUsage]
    from sqlalchemy.sql import Select
    from sqlalchemy.sql.elements import BooleanClauseList

SQLAlchemyConfig = Union[SQLAlchemyAsyncConfig, SQLAlchemySyncConfig]
SQLAlchemyConfigT = TypeVar("SQLAlchemyConfigT", bound=SQLAlchemyConfig)
SessionModelT = TypeVar("SessionModelT", bound="SessionModelMixin")

SESSION_ID_MAX_LENGTH = 255

_POSTGRES_VERSION_SUPPORTING_MERGE: Final = 15

_DISABLE_POSTGRES_MERGE: Final = True


@declarative_mixin
class SessionModelMixin(UUIDv7Base):

    __abstract__ = True

    @declared_attr.directive
    @classmethod
    def __table_args__(cls) -> "TableArgsType":
        return (
            UniqueConstraint(
                cls.session_id,
                name=f"uq_{cls.__tablename__}_session_id",
            ).ddl_if(callable_=cls._create_unique_session_id_constraint),
            Index(
                f"ix_{cls.__tablename__}_session_id_unique",
                cls.session_id,
                unique=True,
            ).ddl_if(callable_=cls._create_unique_session_id_index),
        )

    @declared_attr
    def session_id(cls) -> Mapped[str]:
        pass

    @declared_attr
    def data(cls) -> Mapped[bytes]:
        pass

    @declared_attr
    def expires_at(cls) -> Mapped[datetime.datetime]:
        pass

    @classmethod
    def _create_unique_session_id_index(cls, *_: Any, **kwargs: Any) -> bool:
        pass

    @classmethod
    def _create_unique_session_id_constraint(cls, *_: Any, **kwargs: Any) -> bool:
        pass

    @hybrid_property
    def is_expired(self) -> bool:  # pyright: ignore
        pass

    @is_expired.expression  # type: ignore[no-redef]
    def is_expired(cls) -> "BooleanClauseList":  # noqa: N805
        pass


class SQLAlchemySessionBackendBase(ServerSideSessionBackend, ABC, Generic[SQLAlchemyConfigT]):

    __slots__ = ("_model", "_session_maker")

    def __init__(
        self,
        config: "ServerSideSessionConfig",
        alchemy_config: "SQLAlchemyConfigT",
        model: "type[SessionModelMixin]",
    ) -> None:
        """Initialize `BaseSQLAlchemyBackend`.

        Args:
            config: An instance of `SQLAlchemyBackendConfig`
            alchemy_config: An instance of `SQLAlchemyConfig`
            model: A mapped model subclassing `SessionModelMixin`
        """
        self._model = model
        self._config = config
        self._alchemy = alchemy_config

    def __deepcopy__(self, memo: dict[int, Any]) -> "SQLAlchemySessionBackendBase[SQLAlchemyConfigT]":
        """Custom deepcopy implementation to handle unpicklable SQLAlchemy objects."""
        cls = self.__class__
        new_obj = cls.__new__(cls)
        memo[id(self)] = new_obj

        try:
            new_obj._config = deepcopy(self.config, memo)  # noqa: SLF001
        except (TypeError, AttributeError):
            new_obj._config = self.config  # noqa: SLF001

        new_obj._model = self.model  # noqa: SLF001

        new_obj._alchemy = self.alchemy  # noqa: SLF001

        return new_obj

    def _select_session_obj(self, session_id: str) -> "Select[tuple[SessionModelMixin]]":
        return select(self._model).where(self._model.session_id == session_id)

    def _update_session_expiry(self, session_obj: "SessionModelMixin") -> None:
        session_obj.expires_at = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(
            seconds=self.config.max_age
        )

    @staticmethod
    def supports_merge(dialect: "Optional[Dialect]" = None, force_disable_merge: bool = False) -> bool:
        pass

    @staticmethod
    def supports_upsert(dialect: "Optional[Dialect]" = None, force_disable_upsert: bool = False) -> bool:
        pass

    @abstractmethod
    async def delete_expired(self) -> None:
        """Delete all expired sessions from the database."""

    @property
    def model(self) -> "type[SessionModelMixin]":
        return self._model

    @property
    def config(self) -> "ServerSideSessionConfig":
        return self._config

    @config.setter
    def config(self, value: "ServerSideSessionConfig") -> None:
        self._config = value

    @property
    def alchemy(self) -> "SQLAlchemyConfigT":
        pass

    @property
    def _backend_class(self) -> "type[Union[SQLAlchemySyncSessionBackend, SQLAlchemyAsyncSessionBackend]]":
        pass


class SQLAlchemyAsyncSessionBackend(SQLAlchemySessionBackendBase[SQLAlchemyAsyncConfig]):

    async def _get_session_obj(self, *, db_session: "AsyncSession", session_id: str) -> Optional[SessionModelMixin]:
        return (
            cast(
                "ScalarResult[Optional[SessionModelMixin]]",
                await db_session.scalars(self._select_session_obj(session_id)),
            )
        ).one_or_none()

    async def get(self, /, session_id: str, store: "Store") -> Optional[bytes]:
        """Retrieve data associated with `session_id`.

        Args:
            session_id: The session-ID
            store: The store to get the session from (not used in this backend)

        Returns:
            The session data, if existing, otherwise `None`.
        """
        session_id = session_id[:SESSION_ID_MAX_LENGTH] if len(session_id) > SESSION_ID_MAX_LENGTH else session_id

        async with self.alchemy.get_session() as db_session:
            session_obj = await self._get_session_obj(db_session=db_session, session_id=session_id)
            if session_obj:
                if not session_obj.is_expired:
                    data = session_obj.data
                    self._update_session_expiry(session_obj)
                    await db_session.commit()
                    return data
                await db_session.delete(session_obj)
                await db_session.commit()
        return None

    async def set(self, /, session_id: str, data: bytes, store: "Store") -> None:
        pass

    async def delete(self, /, session_id: str, store: "Store") -> None:
        """Delete the data associated with `session_id`. Fails silently if no such session-ID exists.

        Args:
            session_id: The session-ID
            store: The store to delete the session from (not used in this backend)
        """
        session_id = session_id[:SESSION_ID_MAX_LENGTH] if len(session_id) > SESSION_ID_MAX_LENGTH else session_id

        async with self.alchemy.get_session() as db_session:
            await db_session.execute(delete(self._model).where(self._model.session_id == session_id))
            await db_session.commit()

    async def delete_all(self, /, store: "Store") -> None:
        pass

    async def delete_expired(self) -> None:
        pass


class SQLAlchemySyncSessionBackend(SQLAlchemySessionBackendBase[SQLAlchemySyncConfig]):

    def _get_session_obj(self, *, db_session: "Session", session_id: str) -> "Optional[SessionModelMixin]":
        return db_session.scalars(self._select_session_obj(session_id)).one_or_none()

    def _get_sync(self, session_id: str) -> Optional[bytes]:
        pass

    async def get(self, /, session_id: str, store: "Store") -> Optional[bytes]:
        """Retrieve data associated with `session_id`.

        Args:
            session_id: The session-ID
            store: The store to get the session from

        Returns:
            The session data, if existing, otherwise `None`.
        """
        return await async_(self._get_sync)(session_id)

    def _set_sync(self, session_id: str, data: bytes) -> None:
        pass

    async def set(self, /, session_id: str, data: bytes, store: "Store") -> None:
        pass

    def _delete_sync(self, session_id: str) -> None:
        pass

    async def delete(self, /, session_id: str, store: "Store") -> None:
        """Delete the data associated with `session_id`. Fails silently if no such session-ID exists.

        Args:
            session_id: The session-ID
            store: The store to delete the session from
        """
        return await async_(self._delete_sync)(session_id)

    def _delete_all_sync(self) -> None:
        pass

    async def delete_all(self) -> None:
        pass

    def _delete_expired_sync(self) -> None:
        pass

    async def delete_expired(self) -> None:
        pass
