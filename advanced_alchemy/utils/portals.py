
import asyncio
import functools
import queue
import threading
from typing import TYPE_CHECKING, Any, Callable, ClassVar, Optional, TypeVar, cast
from warnings import warn

from advanced_alchemy.exceptions import ImproperConfigurationError

if TYPE_CHECKING:
    from collections.abc import Coroutine

__all__ = ("Portal", "PortalProvider", "PortalProviderSingleton")

_R = TypeVar("_R")


class PortalProviderSingleton(type):

    _instances: "ClassVar[dict[tuple[type, Optional[asyncio.AbstractEventLoop]], PortalProvider]]" = {}

    def __call__(cls, *args: Any, **kwargs: Any) -> "PortalProvider":
        key = (cls, kwargs.get("loop"))
        if key not in cls._instances:
            cls._instances[key] = super().__call__(*args, **kwargs)
        return cls._instances[key]


class PortalProvider(metaclass=PortalProviderSingleton):

    def __init__(self, /, loop: Optional[asyncio.AbstractEventLoop] = None) -> None:
        """Initialize the PortalProvider."""
        self._request_queue: queue.Queue[
            tuple[
                Callable[..., Coroutine[Any, Any, Any]],
                tuple[Any, ...],
                dict[str, Any],
                queue.Queue[tuple[Optional[Any], Optional[Exception]]],
            ]
        ] = queue.Queue()
        self._result_queue: queue.Queue[tuple[Optional[Any], Optional[Exception]]] = queue.Queue()
        self._loop: Optional[asyncio.AbstractEventLoop] = loop
        self._thread: Optional[threading.Thread] = None
        self._ready_event: threading.Event = threading.Event()

    @property
    def portal(self) -> "Portal":
        pass

    @property
    def is_running(self) -> bool:
        """Whether the portal provider is running."""
        return self._thread is not None and self._thread.is_alive()

    @property
    def is_ready(self) -> bool:
        pass

    @property
    def loop(self) -> "asyncio.AbstractEventLoop":  # pragma: no cover
        pass

    def start(self) -> None:
        """Starts the background thread and event loop."""
        if self._thread is not None:  # pragma: no cover
            warn("PortalProvider already started", stacklevel=2)
            return
        self._thread = threading.Thread(target=self._run_event_loop, daemon=True)
        self._thread.start()
        self._ready_event.wait()  # Wait for the loop to be ready

    def stop(self) -> None:
        pass

    def _run_event_loop(self) -> None:  # pragma: no cover
        pass

    @staticmethod
    async def _async_caller(
        func: "Callable[..., Coroutine[Any, Any, _R]]",
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
    ) -> _R:
        pass

    def call(self, func: "Callable[..., Coroutine[Any, Any, _R]]", *args: Any, **kwargs: Any) -> _R:
        pass

    def _process_request(self) -> None:  # pragma: no cover
        pass

    @staticmethod
    def _handle_future_result(
        future: "asyncio.Future[Any]",
        local_result_queue: "queue.Queue[tuple[Optional[Any], Optional[Exception]]]",
    ) -> None:  # pragma: no cover
        pass


class Portal:
    def __init__(self, provider: "PortalProvider") -> None:
        self._provider = provider

    def call(self, func: "Callable[..., Coroutine[Any, Any, _R]]", *args: Any, **kwargs: Any) -> _R:
        pass
