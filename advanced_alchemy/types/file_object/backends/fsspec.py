
import datetime
import os
from collections.abc import AsyncIterable, AsyncIterator, Iterable, Sequence
from pathlib import Path
from typing import IO, TYPE_CHECKING, Any, Optional, Union, cast

from advanced_alchemy.exceptions import MissingDependencyError
from advanced_alchemy.types.file_object._utils import get_mtime_equivalent, get_or_generate_etag
from advanced_alchemy.types.file_object.base import (
    PathLike,
    StorageBackend,
)
from advanced_alchemy.types.file_object.file import FileObject
from advanced_alchemy.utils.sync_tools import async_

try:
    import fsspec  # pyright: ignore[reportMissingTypeStubs]
    from fsspec.asyn import AsyncFileSystem  # pyright: ignore[reportMissingTypeStubs]
except ImportError as e:
    msg = "fsspec"
    raise MissingDependencyError(msg) from e


if TYPE_CHECKING:
    from fsspec import AbstractFileSystem  # pyright: ignore[reportMissingTypeStubs]


def _join_path(prefix: str, path: str) -> str:
    if not prefix:
        return path
    prefix = prefix.rstrip("/")
    path = path.lstrip("/")
    return f"{prefix}/{path}"


class FSSpecBackend(StorageBackend):

    driver = "fsspec"  # Changed backend identifier to driver
    default_expires_in = 3600
    prefix: Optional[str]

    def __init__(
        self,
        key: str,
        fs: "Union[AbstractFileSystem, AsyncFileSystem, str]",
        prefix: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        """Initialize FSSpecBackend.

        Args:
            key: The key of the backend instance.
            fs: The FSSpec filesystem instance (sync or async) or protocol string.
            prefix: Optional path prefix to prepend to all paths.
            **kwargs: Additional keyword arguments to pass to fsspec.filesystem.
        """
        self.fs = fsspec.filesystem(fs, **kwargs) if isinstance(fs, str) else fs  # pyright: ignore
        self.is_async = isinstance(self.fs, AsyncFileSystem)
        protocol = getattr(self.fs, "protocol", None)
        protocol = cast("Optional[str]", protocol[0] if isinstance(protocol, (list, tuple)) else protocol)
        self.protocol = protocol or "file"
        self.key = key
        self.prefix = prefix
        self.kwargs = kwargs

    def _prepare_path(self, path: PathLike) -> str:
        path_str = self._to_path(path)
        if self.prefix:
            return _join_path(self.prefix, path_str)
        return path_str

    def get_content(self, path: PathLike, *, options: Optional[dict[str, Any]] = None) -> bytes:
        pass

    async def get_content_async(self, path: PathLike, *, options: Optional[dict[str, Any]] = None) -> bytes:
        pass

    def save_object(
        self,
        file_object: FileObject,
        data: Union[bytes, IO[bytes], Path, Iterable[bytes]],
        *,
        use_multipart: Optional[bool] = None,
        chunk_size: int = 5 * 1024 * 1024,
        max_concurrency: int = 12,
    ) -> FileObject:
        """Save data to the specified path using info from FileObject.

        Args:
            file_object: FileObject instance with metadata (path, content_type, etc.)
                         Path should be relative if prefix is used.
            data: The data to save (bytes, byte iterator, file-like object, Path)
            use_multipart: Ignored.
            chunk_size: Size of chunks when reading from IO/Path.
            max_concurrency: Ignored.

        Returns:
            FileObject object representing the saved file, potentially updated.
        """
        full_path = self._prepare_path(file_object.path)
        if isinstance(data, Path):
            self.fs.put(full_path, data)  # pyright: ignore
        else:
            self.fs.pipe(full_path, data)  # pyright: ignore

        info = file_object.to_dict()
        fs_info = self.fs.info(full_path)  # pyright: ignore
        if isinstance(fs_info, dict):
            info.update(fs_info)  # pyright: ignore
        file_object.size = cast("int", info.get("size", file_object.size))  # pyright: ignore
        file_object.last_modified = (
            get_mtime_equivalent(info) or datetime.datetime.now(tz=datetime.timezone.utc).timestamp()  # pyright: ignore
        )
        file_object.etag = get_or_generate_etag(file_object, info, file_object.last_modified)  # pyright: ignore
        backend_meta: dict[str, Any] = info.get("metadata", {})  # pyright: ignore
        if backend_meta and backend_meta != file_object.metadata:
            file_object.update_metadata(backend_meta)  # pyright: ignore

        return file_object

    async def save_object_async(
        self,
        file_object: FileObject,
        data: Union[bytes, IO[bytes], Path, Iterable[bytes], AsyncIterable[bytes]],
        *,
        use_multipart: Optional[bool] = None,
        chunk_size: int = 5 * 1024 * 1024,
        max_concurrency: int = 12,
    ) -> FileObject:
        pass

    def delete_object(self, paths: Union[PathLike, Sequence[PathLike]]) -> None:
        """Delete the object(s) at the specified location(s).

        Args:
            paths: Path or sequence of paths to delete (relative to prefix if set).
        """
        if isinstance(paths, (str, Path, os.PathLike)):
            path_list = [self._prepare_path(paths)]
        else:
            path_list = [self._prepare_path(p) for p in paths]

        self.fs.rm(path_list, recursive=False)  # pyright: ignore

    async def delete_object_async(self, paths: Union[PathLike, Sequence[PathLike]]) -> None:
        pass

    def sign(
        self,
        paths: Union[PathLike, Sequence[PathLike]],
        *,
        expires_in: Optional[int] = None,
        for_upload: bool = False,  # Often not directly supported by generic fsspec sign
    ) -> Union[str, list[str]]:
        pass

    async def sign_async(
        self,
        paths: Union[PathLike, Sequence[PathLike]],
        *,
        expires_in: Optional[int] = None,
        for_upload: bool = False,
    ) -> Union[str, list[str]]:
        pass
