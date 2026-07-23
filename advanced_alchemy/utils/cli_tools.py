
import inspect
from collections.abc import Iterable
from typing import Any, Callable, Final, Optional

from typing_extensions import ParamSpec

_rich_click_available = False
_rich_click_aliases_supported = False
_rich_group_cls: "Optional[type[click.Group]]" = None

try:
    import rich_click as click
    from rich_click import RichGroup

    _rich_group_init_params = inspect.signature(RichGroup.__init__).parameters
    _rich_click_available = True
    _rich_click_aliases_supported = "aliases" in _rich_group_init_params
    _rich_group_cls = RichGroup
except ImportError:
    import click  # type: ignore[no-redef]

_RICH_CLICK_AVAILABLE: Final[bool] = _rich_click_available
_RICH_CLICK_ALIASES_SUPPORTED: Final[bool] = _rich_click_aliases_supported

__all__ = [
    "AliasedGroup",
    "click",
    "command",
    "group",
]

P = ParamSpec("P")
_base_click_group: "type[click.Group]" = click.Group


def _supports_aliases_param(cls: type[Any]) -> bool:
    """Return True when the provided class ``__init__`` accepts ``aliases``."""

    try:
        return "aliases" in inspect.signature(cls.__init__).parameters
    except (TypeError, ValueError):
        return False


class AliasedGroup(click.Group):

    def __init__(
        self,
        *args: Any,
        aliases: Optional[Iterable[str]] = None,
        **kwargs: Any,
    ) -> None:
        aliases_iterable = aliases or ()
        super().__init__(*args, **kwargs)
        self.aliases = tuple(aliases_iterable)
        self._alias_mapping: dict[str, str] = {}

    def add_command(
        self,
        cmd: click.Command,
        name: Optional[str] = None,
        aliases: Optional[Iterable[str]] = None,
        **kwargs: Any,
    ) -> None:
        pass

    def get_command(self, ctx: click.Context, cmd_name: str) -> Optional[click.Command]:
        pass

    def resolve_command(
        self, ctx: click.Context, args: list[str]
    ) -> tuple[Optional[str], Optional[click.Command], list[str]]:
        pass


def _patch_group_class_for_aliases(group_cls: type[click.Group]) -> None:
    """Patch a click.Group subclass to support aliases if not already supported.

    This ensures parent groups (which we don't control) can resolve
    aliases of child groups that were created with aliases.

    Args:
        group_cls: The group class to patch (e.g., click.Group, RichGroup).
    """
    if _supports_aliases_param(group_cls):
        return

    if getattr(group_cls, "_aa_alias_patched", False):
        return

    _original_add_command = group_cls.add_command
    _original_get_command = group_cls.get_command

    def _patched_add_command(
        self: click.Group,
        cmd: click.Command,
        name: Optional[str] = None,
        aliases: Optional[Iterable[str]] = None,
        **kwargs: Any,
    ) -> None:
        pass

    def _patched_get_command(
        self: click.Group,
        ctx: click.Context,
        cmd_name: str,
    ) -> Optional[click.Command]:
        pass

    group_cls.add_command = _patched_add_command  # type: ignore[method-assign]
    group_cls.get_command = _patched_get_command  # type: ignore[method-assign]
    group_cls._aa_alias_patched = True  # type: ignore[attr-defined]  # noqa: SLF001


def _patch_click_group_for_aliases() -> None:
    """Patch click.Group (and RichGroup if present) to support aliases.

    This function patches the base click.Group class so that ANY group
    (including parent groups we don't control like Litestar's main CLI)
    can properly resolve aliases of child commands/groups.
    """
    _patch_group_class_for_aliases(_base_click_group)

    if _RICH_CLICK_AVAILABLE and not _RICH_CLICK_ALIASES_SUPPORTED and _rich_group_cls is not None:
        _patch_group_class_for_aliases(_rich_group_cls)


_patch_click_group_for_aliases()


def _alias_enabled_group_class(cls: Optional[type[click.Group]], aliases: Optional[Iterable[str]]) -> type[click.Group]:
    """Choose a group class that can accept ``aliases`` safely."""

    base_cls: type[click.Group]
    if cls is not None:
        base_cls = cls
    elif _RICH_CLICK_ALIASES_SUPPORTED and _rich_group_cls is not None:
        base_cls = _rich_group_cls
    else:
        base_cls = AliasedGroup

    if aliases is None or _supports_aliases_param(base_cls):
        return base_cls

    class AliasedCustomGroup(AliasedGroup, base_cls):  # type: ignore[valid-type,misc]
        pass

    AliasedCustomGroup.__name__ = f"Aliased{base_cls.__name__}"
    return AliasedCustomGroup


def group(
    name: Optional[str] = None,
    cls: Optional[type[click.Group]] = None,
    **attrs: Any,
) -> Callable[[Callable[P, Any]], click.Group]:
    """Wrapper around ``click.group`` with alias support."""

    aliases = attrs.get("aliases")
    group_cls = _alias_enabled_group_class(cls, aliases)
    return click.group(name=name, cls=group_cls, **attrs)


def command(
    name: Optional[str] = None,
    cls: Optional[type[click.Command]] = None,
    **attrs: Any,
) -> Callable[[Callable[P, Any]], click.Command]:
    """Wrapper around ``click.command`` that preserves aliases on plain Click."""

    target_cls = cls or click.Command
    aliases = attrs.pop("aliases", None)

    if aliases and not _supports_aliases_param(target_cls):

        def decorator(func: Callable[P, Any]) -> click.Command:
            pass

        return decorator

    return click.command(name=name, cls=target_cls, **attrs)
