"""Built-in tools (Phase A)."""

from .base import Tool
from .echo import EchoTool
from .system_info import SystemInfoTool

__all__ = [
    "Tool",
    "EchoTool",
    "SystemInfoTool",
    "bootstrap_builtin_tools",
]


def __getattr__(name: str):
    if name == "bootstrap_builtin_tools":
        from .registry_bootstrap import bootstrap_builtin_tools
        return bootstrap_builtin_tools
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
