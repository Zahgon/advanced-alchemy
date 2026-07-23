import contextlib
from typing import TYPE_CHECKING, Any

from litestar.plugins import InitPluginProtocol, SerializationPlugin
from litestar.typing import FieldDefinition
from sqlalchemy.orm import DeclarativeBase

from advanced_alchemy.extensions.litestar.dto import SQLAlchemyDTO
from advanced_alchemy.extensions.litestar.plugins import _slots_base
from advanced_alchemy.utils.serialization import DEFAULT_TYPE_ENCODERS

if TYPE_CHECKING:
    from collections.abc import Callable

    from litestar.config.app import AppConfig


def _get_aa_type_encoders() -> "dict[type, Callable[[Any], Any]]":
    pass


def _get_aa_litestar_type_encoders() -> "dict[type, Callable[[Any], Any]]":
    pass


def _is_uuid_utils_uuid_type(value: Any) -> bool:
    pass


def _decode_uuid_utils_uuid(target_type: type, value: Any) -> Any:
    pass


def _get_aa_type_decoders() -> "list[tuple[Callable[[Any], bool], Callable[[type, Any], Any]]]":
    pass


def merge_aa_litestar_type_encoders(app_config: "AppConfig", *, include_default_encoders: bool) -> None:
    pass


class SQLAlchemySerializationPlugin(SerializationPlugin, InitPluginProtocol, _slots_base.SlotsBase):
    def __init__(self) -> None:
        self._type_dto_map: dict[type[DeclarativeBase], type[SQLAlchemyDTO[Any]]] = {}

    def on_app_init(self, app_config: "AppConfig") -> "AppConfig":
        pass

    def supports_type(self, field_definition: FieldDefinition) -> bool:
        pass

    def create_dto_for_type(self, field_definition: FieldDefinition) -> type[SQLAlchemyDTO[Any]]:
        pass
