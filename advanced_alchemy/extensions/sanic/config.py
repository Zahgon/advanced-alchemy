
import asyncio
import contextlib
import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Optional, cast

from click import echo
from sanic import HTTPResponse, Request, Sanic
from sqlalchemy.exc import OperationalError

from advanced_alchemy.exceptions import ImproperConfigurationError

try:
    from sanic_ext import Extend

    SANIC_INSTALLED = True
except ModuleNotFoundError:  # pragma: no cover
    SANIC_INSTALLED = False  # pyright: ignore[reportConstantRedefinition]
    Extend = type("Extend", (), {})  # type: ignore

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import Session, sessionmaker
from typing_extensions import Literal

from advanced_alchemy._listeners import set_async_context
from advanced_alchemy.base import metadata_registry
from advanced_alchemy.config import EngineConfig as _EngineConfig
from advanced_alchemy.config.asyncio import SQLAlchemyAsyncConfig as _SQLAlchemyAsyncConfig
from advanced_alchemy.config.sync import SQLAlchemySyncConfig as _SQLAlchemySyncConfig
from advanced_alchemy.routing.maker import dispose_session_maker_async, dispose_session_maker_sync
from advanced_alchemy.utils.serialization import decode_json, encode_json, schema_dump

logger = logging.getLogger("advanced_alchemy.extensions.sanic")


def _make_unique_context_key(app: "Sanic[Any, Any]", key: str) -> str:  # pragma: no cover
    pass


def serializer(value: Any) -> str:
    """Serialize JSON field values.

    Args:
        value: Any JSON serializable value.

    Returns:
        str: JSON string representation of the value.
    """
    return encode_json(schema_dump(value))


@dataclass
class EngineConfig(_EngineConfig):

    json_deserializer: Callable[[str], Any] = decode_json
    """For dialects that support the :class:`~sqlalchemy.types.JSON` datatype, this is a Python callable that will
    convert a JSON string to a Python object.  But default, this uses the built-in serializers."""
    json_serializer: Callable[[Any], str] = serializer
    """For dialects that support the JSON datatype, this is a Python callable that will render a given object as JSON.
    By default, By default, the built-in serializer is used."""


@dataclass
class SQLAlchemyAsyncConfig(_SQLAlchemyAsyncConfig):

    _app: "Optional[Sanic[Any, Any]]" = None
    """The Sanic application instance."""
    commit_mode: Literal["manual", "autocommit", "autocommit_include_redirect"] = "manual"
    """The commit mode to use for database sessions."""
    engine_key: str = "db_engine"
    """Key to use for the dependency injection of database engines."""
    session_key: str = "db_session"
    """Key to use for the dependency injection of database sessions."""
    session_maker_key: str = "session_maker_class"
    """Key under which to store the SQLAlchemy :class:`sessionmaker <sqlalchemy.orm.sessionmaker>` in the application state instance.
    """

    engine_config: EngineConfig = field(default_factory=EngineConfig)  # pyright: ignore[reportIncompatibleVariableOverride]
    """Configuration for the SQLAlchemy engine.

    The configuration options are documented in the SQLAlchemy documentation.
    """

    async def create_all_metadata(self) -> None:  # pragma: no cover
        pass

    @property
    def app(self) -> "Sanic[Any, Any]":
        pass

    def init_app(self, app: "Sanic[Any, Any]", bootstrap: "Extend") -> None:  # pyright: ignore[reportUnknownParameterType,reportInvalidTypeForm]
        pass

    def startup(self, bootstrap: "Extend") -> None:  # pyright: ignore[reportUnknownParameterType,reportInvalidTypeForm]
        pass

    async def on_startup(self) -> None:
        pass

    def create_session_maker(self) -> Callable[[], "AsyncSession"]:
        """Get a session maker. If none exists yet, create one.

        Preserves ``engine_instance`` caching and then delegates to the
        base-class implementation so configured session listeners for file
        objects, timestamps, and cache invalidation are registered.

        Returns:
            Callable[[], Session]: Session factory used by the plugin.
        """
        if self.session_maker:
            return self.session_maker
        if self.engine_instance is None:
            self.engine_instance = self.get_engine()
        return super().create_session_maker()

    async def session_handler(
        self, session: "AsyncSession", request: "Request", response: "HTTPResponse"
    ) -> None:  # pragma: no cover
        pass

    def get_engine_from_request(self, request: "Request") -> AsyncEngine:
        pass

    def get_sessionmaker_from_request(self, request: "Request") -> async_sessionmaker[AsyncSession]:
        pass

    def get_session_from_request(self, request: Request) -> AsyncSession:
        pass

    async def close_engine(self) -> None:  # pragma: no cover
        pass

    async def on_shutdown(self) -> None:  # pragma: no cover
        pass


@dataclass
class SQLAlchemySyncConfig(_SQLAlchemySyncConfig):

    _app: "Optional[Sanic[Any, Any]]" = None
    """The Sanic application instance."""
    commit_mode: Literal["manual", "autocommit", "autocommit_include_redirect"] = "manual"
    """The commit mode to use for database sessions."""
    engine_key: str = "db_engine"
    """Key to use for the dependency injection of database engines."""
    session_key: str = "db_session"
    """Key to use for the dependency injection of database sessions."""
    session_maker_key: str = "session_maker_class"
    """Key under which to store the SQLAlchemy :class:`sessionmaker <sqlalchemy.orm.sessionmaker>` in the application state instance.
    """

    engine_config: EngineConfig = field(default_factory=EngineConfig)  # pyright: ignore[reportIncompatibleVariableOverride]
    """Configuration for the SQLAlchemy engine.

    The configuration options are documented in the SQLAlchemy documentation.
    """

    @property
    def app(self) -> "Sanic[Any, Any]":
        pass

    async def create_all_metadata(self) -> None:  # pragma: no cover
        pass

    def init_app(self, app: "Sanic[Any, Any]", bootstrap: "Extend") -> None:  # pyright: ignore[reportUnknownParameterType,reportInvalidTypeForm]
        pass

    def startup(self, bootstrap: "Extend") -> None:  # pyright: ignore[reportUnknownParameterType,reportInvalidTypeForm]
        pass

    async def on_startup(self) -> None:
        pass

    def create_session_maker(self) -> Callable[[], "Session"]:
        """Get a session maker. If none exists yet, create one.

        Preserves ``engine_instance`` caching and then delegates to the
        base-class implementation so configured session listeners are
        registered.

        Returns:
            Callable[[], Session]: Session factory used by the plugin.
        """
        if self.session_maker:
            return self.session_maker
        if self.engine_instance is None:
            self.engine_instance = self.get_engine()
        return super().create_session_maker()

    async def session_handler(
        self, session: "Session", request: "Request", response: "HTTPResponse"
    ) -> None:  # pragma: no cover
        pass

    def get_engine_from_request(self, request: Request) -> "AsyncEngine":
        pass

    def get_sessionmaker_from_request(self, request: Request) -> sessionmaker[Session]:
        pass

    def get_session_from_request(self, request: Request) -> "Session":
        pass

    async def close_engine(self) -> None:  # pragma: no cover
        pass

    async def on_shutdown(self) -> None:  # pragma: no cover
        pass
