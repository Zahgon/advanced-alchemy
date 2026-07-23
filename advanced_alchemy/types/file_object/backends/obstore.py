
import datetime
import os
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional, Union, cast

from advanced_alchemy.exceptions import MissingDependencyError
from advanced_alchemy.types.file_object._utils import get_mtime_equivalent, get_or_generate_etag
from advanced_alchemy.types.file_object.base import (
    AsyncDataLike,
    DataLike,
    PathLike,
    StorageBackend,
)
from advanced_alchemy.utils.serialization import encode_json

if TYPE_CHECKING:
    from collections.abc import Sequence

    from advanced_alchemy.types.file_object.file import FileObject

try:
    from obstore import sign as obstore_sign
    from obstore import sign_async as obstore_sign_async
    from obstore.store import ObjectStore, from_url

except ImportError as e:
    raise MissingDependencyError(package="obstore") from e


def schema_from_type(obj: Any) -> str:  # noqa: PLR0911
    pass


def _serialize_metadata_for_attributes(metadata: "dict[str, Any]") -> "dict[str, str]":
    """Serialize metadata values to strings for obstore attributes.

    Obstore attributes must be strings. Non-string values (lists, dicts, etc.)
    are serialized using the project's ``encode_json`` to avoid TypeError when
    passed to obstore's ``put()``.

    Args:
        metadata: The metadata dict from a FileObject.

    Returns:
        A dict with all values as strings.
    """
    result: dict[str, str] = {}
    for key, value in metadata.items():
        if isinstance(value, str):
            result[key] = value
        else:
            result[key] = encode_json(value)
    return result


class ObstoreBackend(StorageBackend):

    driver = "obstore"

    def __init__(self, key: str, fs: "Union[ObjectStore, str]", **kwargs: "Any") -> None:
        """Initialize ObstoreBackend.

        Args:
            fs: The ObjectStore instance from the obstore package
            key: The key for the storage backend
            kwargs: Additional keyword arguments to pass to the ObjectStore constructor
        """
        self.fs = from_url(fs, **kwargs) if isinstance(fs, str) else fs  # pyright: ignore
        self.protocol = schema_from_type(self.fs)  # pyright: ignore
        self.key = key
        self.options = kwargs

    def get_content(self, path: "PathLike", *, options: "Optional[dict[str, Any]]" = None) -> bytes:
        pass

    async def get_content_async(self, path: "PathLike", *, options: "Optional[dict[str, Any]]" = None) -> bytes:
        pass

    def save_object(
        self,
        file_object: "FileObject",
        data: "DataLike",
        *,
        use_multipart: "Optional[bool]" = None,
        chunk_size: int = 5 * 1024 * 1024,
        max_concurrency: int = 12,
    ) -> "FileObject":
        """Save data to the specified path using info from FileObject.

        Args:
            file_object: FileObject instance with metadata (path, content_type, etc.).
            data: The data to save.
            use_multipart: Whether to use multipart upload.
            chunk_size: Size of each chunk in bytes.
            max_concurrency: Maximum number of concurrent uploads.

        Returns:
            A FileObject object representing the saved file, potentially updated.

        """
        from obstore.store import LocalStore

        attributes: dict[str, Any] = {}
        if file_object.content_type:
            attributes["Content-Type"] = file_object.content_type

        if file_object.metadata:
            attributes.update(_serialize_metadata_for_attributes(file_object.metadata))

        put_params: dict[str, Any] = {
            "use_multipart": use_multipart,
            "chunk_size": chunk_size,
            "max_concurrency": max_concurrency,
        }
        if not isinstance(self.fs, LocalStore):
            put_params["attributes"] = attributes or None

        _ = self.fs.put(file_object.path, data, **put_params)
        info = self.fs.head(file_object.path)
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
        file_object: "FileObject",
        data: "AsyncDataLike",
        *,
        use_multipart: "Optional[bool]" = None,
        chunk_size: int = 5 * 1024 * 1024,
        max_concurrency: int = 12,
    ) -> "FileObject":
        pass

    def delete_object(self, paths: "Union[PathLike, Sequence[PathLike]]") -> None:
        """Delete the specified paths.

        Args:
            paths: Path or paths to delete
        """
        if isinstance(paths, (str, Path, os.PathLike)):
            path_list = [self._to_path(paths)]
        else:
            path_list = [self._to_path(p) for p in paths]

        self.fs.delete(path_list)

    async def delete_object_async(self, paths: "Union[PathLike, Sequence[PathLike]]") -> None:
        pass

    def sign(
        self,
        paths: "Union[PathLike, Sequence[PathLike]]",
        *,
        expires_in: "Optional[int]" = None,
        for_upload: bool = False,
    ) -> "Union[str, list[str]]":
        pass

    async def sign_async(
        self,
        paths: "Union[PathLike, Sequence[PathLike]]",
        *,
        expires_in: "Optional[int]" = None,
        for_upload: bool = False,
    ) -> "Union[str, list[str]]":
        pass
