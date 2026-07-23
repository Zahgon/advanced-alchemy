
import asyncio
import logging
import sys
from typing import TYPE_CHECKING, Any, Union

if sys.version_info >= (3, 11):
    from builtins import ExceptionGroup
else:
    from exceptiongroup import ExceptionGroup  # type: ignore[import-not-found,unused-ignore]

if TYPE_CHECKING:
    from pathlib import Path

    from advanced_alchemy.types.file_object import FileObject

logger = logging.getLogger("advanced_alchemy")


class FileObjectSessionTracker:

    def __init__(self, raise_on_error: bool = False) -> None:
        """Initialize empty tracking state.

        Args:
            raise_on_error: If True, raise exceptions on file operation failures.
                            If False, log warnings and continue.

        Internal structures:
        - ``pending_saves``: ``FileObject -> data`` to be saved on commit
        - ``pending_deletes``: ``FileObject`` instances to delete on commit
        - ``_saved_in_transaction``: successfully saved objects used for
          selective cleanup on rollback
        """
        self.raise_on_error = raise_on_error
        self.pending_saves: "dict[FileObject, Union[bytes, Path]]" = {}
        self.pending_deletes: "set[FileObject]" = set()
        self._saved_in_transaction: "set[FileObject]" = set()

    def add_pending_save(self, obj: "FileObject", data: "Union[bytes, Path]") -> None:
        pass

    def add_pending_delete(self, obj: "FileObject") -> None:
        pass

    def commit(self) -> None:
        """Process pending saves and deletes after a successful commit."""
        for obj, data in self.pending_saves.items():
            try:
                obj.save(data)
                self._saved_in_transaction.add(obj)
            except Exception:
                if self.raise_on_error:
                    logger.exception("error saving file for object %s", obj)
                    raise
                logger.warning("error saving file for object %s", obj, exc_info=True)

        for obj in self.pending_deletes:
            try:
                obj.delete()
            except FileNotFoundError:
                pass
            except Exception:
                if self.raise_on_error:
                    logger.exception("error deleting file for object %s", obj)
                    raise
                logger.warning("error deleting file for object %s", obj, exc_info=True)

        self.clear()

    async def commit_async(self) -> None:
        pass

    def rollback(self) -> None:
        """Clean up files saved during a transaction that is being rolled back."""
        for obj in self._saved_in_transaction:
            if obj.path:
                try:
                    obj.delete()
                except FileNotFoundError:
                    pass
                except Exception:
                    logger.exception("error deleting file during rollback %s", obj.path or obj)
                    raise
        self.clear()

    async def rollback_async(self) -> None:
        pass

    def clear(self) -> None:
        """Clear the tracker's state."""
        self.pending_saves.clear()
        self.pending_deletes.clear()
        self._saved_in_transaction.clear()
