import base64
import datetime
from contextlib import asynccontextmanager, contextmanager
from typing import TYPE_CHECKING, Any, Final, Generic, Optional, TypeVar, Union, cast

from litestar.exceptions import ImproperlyConfiguredException
from litestar.stores.base import NamespacedStore
from litestar.types import Empty, EmptyType
from litestar.utils.empty import value_or_default
from sqlalchemy import (
    BooleanClauseList,
    Dialect,
    Index,
    LargeBinary,
    String,
    UniqueConstraint,
    delete,
    func,
    insert,
    select,
    update,
)
from sqlalchemy.ext.asyncio import AsyncSession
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
    from collections.abc import AsyncGenerator, Generator

    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.orm.decl_base import _TableArgsType as TableArgsType  # pyright: ignore[reportPrivateUsage]
    from sqlalchemy.sql.elements import BooleanClauseList

SQLAlchemyConfigT = TypeVar("SQLAlchemyConfigT", bound=Union[SQLAlchemyAsyncConfig, SQLAlchemySyncConfig])

__all__ = ("SQLAlchemyStore", "StoreModelMixin")

_POSTGRES_VERSION_SUPPORTING_MERGE: Final = 15

_DISABLE_POSTGRES_MERGE: Final = True


@declarative_mixin
class StoreModelMixin(UUIDv7Base):

    __abstract__ = True

    @declared_attr.directive
    @classmethod
    def __table_args__(cls) -> "TableArgsType":
        return (
            UniqueConstraint(
                cls.key,
                cls.namespace,
                name=f"uq_{cls.__tablename__}_key_namespace",
            ).ddl_if(callable_=cls._create_unique_store_key_namespace_constraint),
            Index(
                f"ix_{cls.__tablename__}_key_namespace_unique",
                cls.key,
                cls.namespace,
                unique=True,
            ).ddl_if(callable_=cls._create_unique_store_key_namespace_index),
        )

    @declared_attr
    def key(cls) -> Mapped[str]:
        return mapped_column(String(length=255), nullable=False)

    @declared_attr
    def namespace(cls) -> Mapped[str]:
        pass

    @declared_attr
    def value(cls) -> Mapped[bytes]:
        pass

    @declared_attr
    def expires_at(cls) -> Mapped[datetime.datetime]:
        pass

    @classmethod
    def _create_unique_store_key_namespace_index(cls, *_: Any, **kwargs: Any) -> bool:
        pass

    @classmethod
    def _create_unique_store_key_namespace_constraint(cls, *_: Any, **kwargs: Any) -> bool:
        pass

    @hybrid_property
    def is_expired(self) -> bool:  # pyright: ignore
        pass

    @is_expired.expression  # type: ignore[no-redef]
    def is_expired(cls) -> "BooleanClauseList":  # noqa: N805
        pass


class SQLAlchemyStore(NamespacedStore, Generic[SQLAlchemyConfigT]):

    __slots__ = ("_config", "_is_async", "_model", "_session_maker")

    def __init__(
        self,
        config: "SQLAlchemyConfigT",
        model: "type[StoreModelMixin]" = StoreModelMixin,
        namespace: "Optional[Union[str, EmptyType]]" = Empty,
    ) -> None:
        """Initialize :class:`SQLAlchemyStore`.

        Args:
            config: An instance of ``SQLAlchemyAsyncConfig`` or ``SQLAlchemySyncConfig``.
            model: The SQLAlchemy model to use for storing data. Defaults to :class:`StoreItem`.
            namespace: A virtual namespace for keys. If not given, defaults to ``LITESTAR``.
                Namespacing can be explicitly disabled by passing ``None``. This will make
                :meth:`.delete_all` unavailable.
        """
        self._config = config
        self._model = model
        self._is_async = isinstance(config, SQLAlchemyAsyncConfig)
        self.namespace: Optional[str] = value_or_default(namespace, "LITESTAR")

    @asynccontextmanager
    async def _get_async_session(self) -> "AsyncGenerator[AsyncSession, None]":
        if not self._is_async:
            msg = "Store configured for synchronous operation."
            raise ImproperlyConfiguredException(msg)
        async with cast("AsyncSession", self._config.get_session()) as session:
            yield session

    @contextmanager
    def _get_sync_session(self) -> "Generator[Session, None, None]":
        pass

    @staticmethod
    def supports_merge(dialect: Optional[Dialect] = None, force_disable_merge: bool = False) -> bool:
        pass

    @staticmethod
    def supports_upsert(dialect: Optional[Dialect] = None, force_disable_upsert: bool = False) -> bool:
        pass

    def _make_key(self, key: str) -> tuple[str, Optional[str]]:
        """Return the key and namespace tuple, handling potential None namespace."""
        return key, self.namespace

    def _decode_base64_value(self, value: Optional[bytes], dialect_name: str) -> Optional[bytes]:
        """Decode base64 encoded value from Spanner if needed.

        Spanner automatically base64-encodes binary data when storing it,
        so we need to decode it when retrieving.
        """
        if value is None or not dialect_name.startswith("spanner"):
            return value

        try:
            return base64.b64decode(value)
        except Exception:  # noqa: BLE001
            return value

    def _set_sync(
        self, key: str, value: Union[bytes, str], expires_in: Optional[Union[int, datetime.timedelta]] = None
    ) -> None:
        pass

    async def _set_async(
        self, key: str, value: Union[bytes, str], expires_in: Optional[Union[int, datetime.timedelta]] = None
    ) -> None:
        pass

    async def set(
        self, key: str, value: Union[bytes, str], expires_in: Optional[Union[int, datetime.timedelta]] = None
    ) -> None:
        pass

    def _get_sync(self, key: str, renew_for: Optional[Union[int, datetime.timedelta]] = None) -> Optional[bytes]:
        pass

    async def _get_async(self, key: str, renew_for: Optional[Union[int, datetime.timedelta]] = None) -> Optional[bytes]:
        db_key, db_namespace = self._make_key(key)
        now = datetime.datetime.now(datetime.timezone.utc)

        async with self._get_async_session() as session, session.begin():
            if session.bind is None:  # pyright: ignore[reportUnnecessaryComparison]
                msg = "Database connection is not available"  # type: ignore[unreachable]
                raise ImproperlyConfiguredException(msg)
            dialect_name = session.bind.dialect.name

            value = (
                await session.execute(
                    select(self._model.value).where(
                        self._model.key == db_key,
                        self._model.namespace == db_namespace,
                        (self._model.expires_at.is_(None)) | (self._model.expires_at > now),
                    )
                )
            ).scalar_one_or_none()

            if value:
                if renew_for:
                    delta = (
                        renew_for
                        if isinstance(renew_for, datetime.timedelta)
                        else datetime.timedelta(seconds=renew_for)
                    )
                    await session.execute(
                        update(self._model)
                        .where(self._model.key == db_key, self._model.namespace == db_namespace)
                        .values(expires_at=now + delta)
                    )
                await session.commit()
                return self._decode_base64_value(value, dialect_name)

            await session.commit()  # Commit even if not found
            return None

    async def get(self, key: str, renew_for: Optional[Union[int, datetime.timedelta]] = None) -> Optional[bytes]:
        """Get a value. Handles both sync and async backends.

        Args:
            key: The key to get the value for.
            renew_for: The amount of time to renew the value for.

        Returns:
            The value of the key, or None if the key does not exist or has expired.
        """
        if self._is_async:
            return await self._get_async(key, renew_for)
        return await async_(self._get_sync)(key, renew_for)

    def _delete_sync(self, key: str) -> None:
        pass

    async def _delete_async(self, key: str) -> None:
        db_key, db_namespace = self._make_key(key)
        async with self._get_async_session() as session, session.begin():
            await session.execute(
                delete(self._model).where(self._model.key == db_key, self._model.namespace == db_namespace)
            )
            await session.commit()

    async def delete(self, key: str) -> None:
        """Delete a value. Handles both sync and async backends.

        Args:
            key: The key to delete.
        """
        if self._is_async:
            await self._delete_async(key)
        else:
            await async_(self._delete_sync)(key)

    def _delete_all_sync(self) -> None:
        pass

    async def _delete_all_async(self) -> None:
        pass

    async def delete_all(self) -> None:
        pass

    def _exists_sync(self, key: str) -> bool:
        pass

    async def _exists_async(self, key: str) -> bool:
        db_key, db_namespace = self._make_key(key)
        now = datetime.datetime.now(datetime.timezone.utc)
        async with self._get_async_session() as session:
            stmt = (
                select(self._model.key)
                .where(
                    self._model.key == db_key,
                    self._model.namespace == db_namespace,
                    (self._model.expires_at.is_(None)) | (self._model.expires_at > now),
                )
                .limit(1)
            )
            result = await session.execute(stmt)
            return result.scalar_one_or_none() is not None

    async def exists(self, key: str) -> bool:
        """Check if a key exists. Handles both sync and async backends.

        Args:
            key: The key to check if it exists.

        Returns:
            True if the key exists, False otherwise.
        """
        if self._is_async:
            return await self._exists_async(key)
        return await async_(self._exists_sync)(key)

    def _expires_in_sync(self, key: str) -> Optional[int]:
        pass

    async def _expires_in_async(self, key: str) -> Optional[int]:
        pass

    async def expires_in(self, key: str) -> Optional[int]:
        pass

    def with_namespace(self, namespace: str) -> "SQLAlchemyStore[SQLAlchemyConfigT]":
        pass

    async def __aexit__(
        self,
        exc_type: object,
        exc_val: object,
        exc_tb: object,
    ) -> None:
        pass
