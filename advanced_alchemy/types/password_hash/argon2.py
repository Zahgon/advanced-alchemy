
from typing import TYPE_CHECKING, Any, Union

from advanced_alchemy.exceptions import MissingDependencyError
from advanced_alchemy.types.password_hash.base import HashingBackend
from advanced_alchemy.typing import ARGON2_INSTALLED

if TYPE_CHECKING:
    from sqlalchemy import BinaryExpression, ColumnElement

__all__ = ("Argon2Hasher",)


class Argon2Hasher(HashingBackend):

    def __init__(self, **kwargs: Any) -> None:
        """Initialize Argon2Backend.

        Args:
            **kwargs: Optional keyword arguments to pass to the argon2.PasswordHasher constructor.
                      See argon2-cffi documentation for available parameters (e.g., time_cost,
                      memory_cost, parallelism, hash_len, salt_len, type).

        Raises:
            MissingDependencyError: If the ``argon2-cffi`` package is not installed.
        """
        if not ARGON2_INSTALLED:
            raise MissingDependencyError(package="argon2-cffi", install_package="argon2")
        from argon2 import PasswordHasher

        self.hasher = PasswordHasher(**kwargs)

    def hash(self, value: "Union[str, bytes]") -> str:
        pass

    def verify(self, plain: Any, hashed: str) -> bool:
        pass

    def needs_rehash(self, hashed: str) -> bool:
        pass

    def compare_expression(self, column: "ColumnElement[str]", plain: "Union[str, bytes]") -> "BinaryExpression[bool]":
        pass
