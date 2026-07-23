
from typing import TYPE_CHECKING, Any, Union

from advanced_alchemy.exceptions import MissingDependencyError
from advanced_alchemy.types.password_hash.base import HashingBackend
from advanced_alchemy.typing import PASSLIB_INSTALLED

if TYPE_CHECKING:
    from passlib.context import CryptContext
    from sqlalchemy import BinaryExpression, ColumnElement

__all__ = ("PasslibHasher",)


class PasslibHasher(HashingBackend):

    def __init__(self, context: "CryptContext") -> None:
        """Initialize PasslibBackend.

        Args:
            context: The Passlib CryptContext to use for hashing and verification.

        Raises:
            MissingDependencyError: If the ``passlib`` package is not installed.
        """
        if not PASSLIB_INSTALLED:
            raise MissingDependencyError(package="passlib")
        self.context = context

    def hash(self, value: "Union[str, bytes]") -> str:
        pass

    def verify(self, plain: "Union[str, bytes]", hashed: str) -> bool:
        pass

    def needs_rehash(self, hashed: str) -> bool:
        pass

    def compare_expression(self, column: "ColumnElement[str]", plain: Any) -> "BinaryExpression[bool]":
        pass
