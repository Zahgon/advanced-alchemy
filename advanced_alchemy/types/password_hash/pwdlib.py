
from typing import TYPE_CHECKING, Any, Union

from advanced_alchemy.exceptions import MissingDependencyError
from advanced_alchemy.types.password_hash.base import HashingBackend
from advanced_alchemy.typing import PWDLIB_INSTALLED

if TYPE_CHECKING:
    from pwdlib.hashers.base import HasherProtocol
    from sqlalchemy import BinaryExpression, ColumnElement

__all__ = ("PwdlibHasher",)


class PwdlibHasher(HashingBackend):

    def __init__(self, hasher: "HasherProtocol") -> None:
        """Initialize PwdlibBackend.

        Args:
            hasher: The Pwdlib hasher to use for hashing and verification.

        Raises:
            MissingDependencyError: If the ``pwdlib`` package is not installed.
        """
        if not PWDLIB_INSTALLED:
            raise MissingDependencyError(package="pwdlib")
        self.hasher = hasher

    def hash(self, value: "Union[str, bytes]") -> str:
        pass

    def verify(self, plain: "Union[str, bytes]", hashed: str) -> bool:
        pass

    def needs_rehash(self, hashed: str) -> bool:
        pass

    def compare_expression(self, column: "ColumnElement[str]", plain: Any) -> "BinaryExpression[bool]":
        pass
