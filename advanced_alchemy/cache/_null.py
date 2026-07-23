
from collections.abc import Awaitable
from typing import Any, Callable, Optional, Protocol, TypeVar

__all__ = (
    "NO_VALUE",
    "AsyncCacheRegionProtocol",
    "NullRegion",
    "SyncCacheRegionProtocol",
)

T = TypeVar("T")


class SyncCacheRegionProtocol(Protocol):

    def get(self, key: str, expiration_time: Optional[int] = None) -> Any: ...

    def get_or_create(
        self,
        key: str,
        creator: Callable[[], T],
        expiration_time: Optional[int] = None,
    ) -> T: ...

    def set(self, key: str, value: Any) -> None: ...

    def delete(self, key: str) -> None: ...

    def invalidate(self) -> None: ...

    def configure(
        self,
        backend: str,
        expiration_time: Optional[int] = None,
        arguments: Optional[dict[str, Any]] = None,
        **kwargs: Any,
    ) -> "SyncCacheRegionProtocol": ...


class AsyncCacheRegionProtocol(Protocol):

    async def get(self, key: str, expiration_time: Optional[int] = None) -> Any: ...

    async def get_or_create(
        self,
        key: str,
        creator: Callable[[], Awaitable[T]],
        expiration_time: Optional[int] = None,
    ) -> T: ...

    async def set(self, key: str, value: Any) -> None: ...

    async def delete(self, key: str) -> None: ...

    async def invalidate(self) -> None: ...

    async def configure(
        self,
        backend: str,
        expiration_time: Optional[int] = None,
        arguments: Optional[dict[str, Any]] = None,
        **kwargs: Any,
    ) -> "AsyncCacheRegionProtocol": ...


class _NoValue:

    __slots__ = ()

    def __repr__(self) -> str:
        return "<NO_VALUE>"


NO_VALUE: Any = _NoValue()


class NullRegion:

    __slots__ = ()

    def get(self, key: str, expiration_time: Optional[int] = None) -> Any:
        """Get a value from the cache (always returns NO_VALUE).

        Args:
            key: The cache key.
            expiration_time: Ignored.

        Returns:
            Always returns NO_VALUE to indicate a cache miss.
        """
        return NO_VALUE

    def get_or_create(
        self,
        key: str,
        creator: Callable[[], T],
        expiration_time: Optional[int] = None,
    ) -> T:
        pass

    def set(self, key: str, value: Any) -> None:
        """Set a value in the cache (no-op).

        Args:
            key: The cache key.
            value: The value to cache.
        """

    def delete(self, key: str) -> None:
        """Delete a value from the cache (no-op).

        Args:
            key: The cache key to delete.
        """

    def invalidate(self) -> None:
        """Invalidate all cached values (no-op)."""

    def configure(
        self,
        backend: str,
        expiration_time: Optional[int] = None,
        arguments: Optional[dict[str, Any]] = None,
        **kwargs: Any,
    ) -> "NullRegion":
        """Configure the region (no-op, returns self).

        Args:
            backend: Ignored.
            expiration_time: Ignored.
            arguments: Ignored.
            **kwargs: Ignored.

        Returns:
            Self for method chaining.
        """
        return self
