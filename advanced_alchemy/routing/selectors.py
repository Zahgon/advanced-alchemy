
import secrets
import threading
from abc import ABC, abstractmethod
from itertools import cycle
from typing import TYPE_CHECKING, Generic, TypeVar, Union

if TYPE_CHECKING:
    from collections.abc import Iterator

    from sqlalchemy import Engine
    from sqlalchemy.ext.asyncio import AsyncEngine


__all__ = (
    "RandomSelector",
    "ReplicaSelector",
    "RoundRobinSelector",
)


EngineT = TypeVar("EngineT", bound="Union[Engine, AsyncEngine]")


class EngineSelector(ABC, Generic[EngineT]):

    __slots__ = ("_engines",)

    def __init__(self, engines: list[EngineT]) -> None:
        """Initialize the selector with a list of engines.

        Args:
            engines: List of database engines.
        """
        self._engines = engines

    def has_engines(self) -> bool:
        pass

    def has_replicas(self) -> bool:
        pass

    @property
    def engines(self) -> list[EngineT]:
        pass

    @property
    def replicas(self) -> list[EngineT]:
        pass

    @abstractmethod
    def next(self) -> EngineT:
        """Select the next engine to use.

        Returns:
            The selected engine.

        Raises:
            RuntimeError: If no engines are available.
        """
        ...


ReplicaSelector = EngineSelector


class RoundRobinSelector(EngineSelector[EngineT]):

    __slots__ = ("_cycle", "_lock")

    def __init__(self, engines: list[EngineT]) -> None:
        """Initialize the round-robin selector.

        Args:
            engines: List of database engines.
        """
        super().__init__(engines)
        self._cycle: Iterator[EngineT] = cycle(engines) if engines else iter([])
        self._lock = threading.Lock()

    def next(self) -> EngineT:
        """Select the next engine in round-robin order.

        Returns:
            The next engine in the cycle.

        Raises:
            RuntimeError: If no engines are configured.
        """
        if not self._engines:
            msg = "No engines configured for round-robin selection"
            raise RuntimeError(msg)
        with self._lock:
            return next(self._cycle)


class RandomSelector(EngineSelector[EngineT]):

    __slots__ = ()

    def next(self) -> EngineT:
        """Select a random engine.

        Returns:
            A randomly selected engine.

        Raises:
            RuntimeError: If no engines are configured.
        """
        if not self._engines:
            msg = "No engines configured for random selection"
            raise RuntimeError(msg)
        return secrets.choice(self._engines)
