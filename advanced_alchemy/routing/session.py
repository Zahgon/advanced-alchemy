
from typing import TYPE_CHECKING, Any, Optional, Union

from sqlalchemy import Delete, Insert, Update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from advanced_alchemy.routing.context import (
    bind_group_var,
    force_primary_var,
    reset_routing_context,
    set_sticky_primary,
    stick_to_primary_var,
)

if TYPE_CHECKING:
    from sqlalchemy import Engine
    from sqlalchemy.ext.asyncio import AsyncEngine
    from sqlalchemy.orm import Mapper

    from advanced_alchemy.config.routing import RoutingConfig
    from advanced_alchemy.routing.selectors import EngineSelector


__all__ = (
    "RoutingAsyncSession",
    "RoutingSyncSession",
)


class RoutingSyncSession(Session):

    _default_engine: "Engine"
    _selectors: "dict[str, EngineSelector[Engine]]"
    _routing_config: "RoutingConfig"

    def __init__(
        self,
        routing_config: "RoutingConfig",
        selectors: "dict[str, EngineSelector[Engine]]",
        default_engine: "Engine",
        **kwargs: Any,
    ) -> None:
        """Initialize the routing session.

        Args:
            routing_config: Configuration for routing behavior.
            selectors: Map of group names to engine selectors.
            default_engine: The default (fallback/write) engine.
            **kwargs: Additional arguments passed to the parent Session.
        """
        kwargs.pop("bind", None)
        kwargs.pop("binds", None)
        super().__init__(**kwargs)
        self._default_engine = default_engine
        self._selectors = selectors
        self._routing_config = routing_config

    def get_bind(
        self,
        mapper: Optional[Union["Mapper[Any]", type[Any]]] = None,
        clause: Optional[Any] = None,
        **kwargs: Any,
    ) -> "Engine":
        pass

    def _get_engine_for_group(self, group: str) -> "Engine":
        pass

    def _should_use_default_group(self, clause: Optional[Any]) -> bool:
        pass

    def _has_for_update(self, clause: Optional[Any]) -> bool:
        pass

    def commit(self) -> None:
        """Commit the transaction and reset routing state."""
        super().commit()
        if self._routing_config.reset_stickiness_on_commit:
            reset_routing_context()

    def rollback(self) -> None:
        """Rollback the transaction and reset routing state."""
        super().rollback()
        reset_routing_context()


class RoutingAsyncSession(AsyncSession):

    sync_session_class: "type[Session]" = RoutingSyncSession

    def __init__(
        self,
        routing_config: "RoutingConfig",
        selectors: "dict[str, EngineSelector[AsyncEngine]]",
        default_engine: "AsyncEngine",
        **kwargs: Any,
    ) -> None:
        """Initialize the async routing session.

        Args:
            routing_config: Configuration for routing behavior.
            selectors: Map of group names to async engine selectors.
            default_engine: The default (fallback/write) async engine.
            **kwargs: Additional arguments passed to the parent AsyncSession.
        """
        kwargs.pop("bind", None)
        kwargs.pop("binds", None)

        sync_selectors = {name: _SyncEngineSelectorWrapper(selector) for name, selector in selectors.items()}

        super().__init__(
            sync_session_class=RoutingSyncSession,
            routing_config=routing_config,
            selectors=sync_selectors,
            default_engine=default_engine.sync_engine,
            **kwargs,
        )
        self._default_engine = default_engine
        self._selectors = selectors
        self._routing_config = routing_config

    @property
    def primary_engine(self) -> "AsyncEngine":
        pass

    @property
    def routing_config(self) -> "RoutingConfig":
        pass


class _SyncEngineSelectorWrapper:

    __slots__ = ("_async_selector",)

    def __init__(self, async_selector: "EngineSelector[AsyncEngine]") -> None:
        """Initialize the wrapper.

        Args:
            async_selector: The async engine selector to wrap.
        """
        self._async_selector = async_selector

    def has_engines(self) -> bool:
        pass

    def has_replicas(self) -> bool:
        pass

    def next(self) -> "Engine":
        """Get the next engine's sync engine.

        Returns:
            The sync engine for the next selection.
        """
        return self._async_selector.next().sync_engine
