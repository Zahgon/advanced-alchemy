
from typing import Any, Callable, Optional

from sqlalchemy import Engine, create_engine
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from advanced_alchemy.config.routing import RoutingConfig, RoutingStrategy
from advanced_alchemy.exceptions import ImproperConfigurationError
from advanced_alchemy.routing.selectors import EngineSelector, RandomSelector, RoundRobinSelector
from advanced_alchemy.routing.session import RoutingAsyncSession, RoutingSyncSession

__all__ = (
    "RoutingAsyncSessionMaker",
    "RoutingSyncSessionMaker",
    "dispose_session_maker_async",
    "dispose_session_maker_sync",
)


class RoutingSyncSessionMaker:

    __slots__ = (
        "_default_engine",
        "_engine_config",
        "_engines",
        "_routing_config",
        "_selectors",
        "_session_config",
    )

    def __init__(
        self,
        routing_config: RoutingConfig,
        engine_config: Optional[dict[str, Any]] = None,
        session_config: Optional[dict[str, Any]] = None,
        create_engine_callable: Callable[[str], Engine] = create_engine,
    ) -> None:
        """Initialize the session maker.

        Args:
            routing_config: Configuration for read/write routing.
            engine_config: Configuration options for engine creation.
            session_config: Configuration options for session creation.
            create_engine_callable: Callable to create engines (for testing).
        """
        self._routing_config = routing_config
        self._engine_config = engine_config or {}
        self._session_config = session_config or {}

        self._engines: dict[str, list[Engine]] = {}
        self._selectors: dict[str, EngineSelector[Engine]] = {}

        for group in routing_config.engines:
            engines_for_group: list[Engine] = []
            for config in routing_config.get_engine_configs(group):
                engine = self._create_engine(config.connection_string, create_engine_callable)
                engines_for_group.append(engine)

            if engines_for_group:
                self._engines[group] = engines_for_group
                self._selectors[group] = self._create_selector(
                    engines_for_group,
                    routing_config.routing_strategy,
                )

        default_group = routing_config.default_group
        if (
            default_group not in self._engines or not self._engines[default_group]
        ) and not routing_config.primary_connection_string:
            msg = (
                f"Default group '{default_group}' has no engines configured. "
                "Ensure 'engines' contains this group or 'primary_connection_string' is set."
            )
            raise ImproperConfigurationError(msg)

        self._default_engine = self._engines[default_group][0]

    def _create_engine(
        self,
        connection_string: str,
        create_engine_callable: Callable[[str], Engine],
    ) -> Engine:
        pass

    def _create_selector(
        self,
        engines: list[Engine],
        strategy: RoutingStrategy,
    ) -> EngineSelector[Engine]:
        pass

    def __call__(self) -> RoutingSyncSession:
        """Create a new routing session.

        Any ``bind`` passed in the session config is ignored because
        routing controls bind selection.

        Returns:
            A new :class:`RoutingSyncSession` instance.
        """
        session_config = self._session_config.copy()
        session_config.pop("bind", None)
        return RoutingSyncSession(
            routing_config=self._routing_config,
            selectors=self._selectors,
            default_engine=self._default_engine,
            **session_config,
        )

    @property
    def primary_engine(self) -> Engine:
        pass

    @property
    def replica_engines(self) -> list[Engine]:
        pass

    def close_all(self) -> None:
        """Close all engines and release connections.

        Call this when shutting down to properly release database connections.
        """
        for engine_list in self._engines.values():
            for engine in engine_list:
                engine.dispose()


class RoutingAsyncSessionMaker:

    __slots__ = (
        "_default_engine",
        "_engine_config",
        "_engines",
        "_routing_config",
        "_selectors",
        "_session_config",
    )

    def __init__(
        self,
        routing_config: RoutingConfig,
        engine_config: Optional[dict[str, Any]] = None,
        session_config: Optional[dict[str, Any]] = None,
        create_engine_callable: Callable[[str], AsyncEngine] = create_async_engine,
    ) -> None:
        """Initialize the async session maker.

        Args:
            routing_config: Configuration for read/write routing.
            engine_config: Configuration options for engine creation.
            session_config: Configuration options for session creation.
            create_engine_callable: Callable to create async engines (for testing).
        """
        self._routing_config = routing_config
        self._engine_config = engine_config or {}
        self._session_config = session_config or {}

        self._engines: dict[str, list[AsyncEngine]] = {}
        self._selectors: dict[str, EngineSelector[AsyncEngine]] = {}

        for group in routing_config.engines:
            engines_for_group: list[AsyncEngine] = []
            for config in routing_config.get_engine_configs(group):
                engine = self._create_engine(config.connection_string, create_engine_callable)
                engines_for_group.append(engine)

            if engines_for_group:
                self._engines[group] = engines_for_group
                self._selectors[group] = self._create_selector(
                    engines_for_group,
                    routing_config.routing_strategy,
                )

        default_group = routing_config.default_group
        if default_group not in self._engines or not self._engines[default_group]:
            msg = (
                f"Default group '{default_group}' has no engines configured. "
                "Ensure 'engines' contains this group or 'primary_connection_string' is set."
            )
            raise ImproperConfigurationError(msg)

        self._default_engine = self._engines[default_group][0]

    def _create_engine(
        self,
        connection_string: str,
        create_engine_callable: Callable[[str], AsyncEngine],
    ) -> AsyncEngine:
        pass

    def _create_selector(
        self,
        engines: list[AsyncEngine],
        strategy: RoutingStrategy,
    ) -> EngineSelector[AsyncEngine]:
        pass

    def __call__(self) -> RoutingAsyncSession:
        """Create a new async routing session.

        Any ``bind`` passed in the session config is ignored because
        routing controls bind selection.

        Returns:
            A new :class:`RoutingAsyncSession` instance.
        """
        session_config = self._session_config.copy()
        session_config.pop("bind", None)
        return RoutingAsyncSession(
            routing_config=self._routing_config,
            selectors=self._selectors,
            default_engine=self._default_engine,
            **session_config,
        )

    @property
    def primary_engine(self) -> AsyncEngine:
        pass

    @property
    def replica_engines(self) -> list[AsyncEngine]:
        pass

    async def close_all(self) -> None:
        """Close all engines and release connections.

        Call this when shutting down to properly release database connections.
        """
        for engine_list in self._engines.values():
            for engine in engine_list:
                await engine.dispose()


def dispose_session_maker_sync(session_maker: Any) -> None:
    """Dispose all engines owned by a sync routing session maker.

    No-op for non-routing session makers; the framework is responsible for
    disposing ``engine_instance`` separately. Use during application shutdown
    to release connections held by routing pools (primary + replicas).

    Args:
        session_maker: A session maker instance (any type).
    """
    if isinstance(session_maker, RoutingSyncSessionMaker):
        session_maker.close_all()


async def dispose_session_maker_async(session_maker: Any) -> None:
    """Dispose all engines owned by an async routing session maker.

    No-op for non-routing session makers; the framework is responsible for
    disposing ``engine_instance`` separately. Use during application shutdown
    to release connections held by routing pools (primary + replicas).

    Args:
        session_maker: A session maker instance (any type).
    """
    if isinstance(session_maker, RoutingAsyncSessionMaker):
        await session_maker.close_all()
