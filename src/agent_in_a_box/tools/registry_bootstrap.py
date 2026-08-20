"""Register built-in Phase A tools on a ToolRegistry."""

from __future__ import annotations

from agent_in_a_box.control_plane.registry import ToolRegistry
from agent_in_a_box.tools.echo import EchoTool
from agent_in_a_box.tools.system_info import SystemInfoTool
from agent_in_a_box.tools.itsm_tools import (
    ItsmSearchTool,
    ItsmGetTool,
    ItsmCreateTool,
    ItsmCommentTool,
    ItsmUpdateTool,
)


def bootstrap_builtin_tools(registry: ToolRegistry | None = None) -> ToolRegistry:
    """
    Create (or reuse) a registry and register built-in tools.
    Safe to call once at process startup.
    """
    reg = registry if registry is not None else ToolRegistry()
    builtins = (
        EchoTool(),
        SystemInfoTool(),
        ItsmSearchTool(),
        ItsmGetTool(),
        ItsmCreateTool(),
        ItsmCommentTool(),
        ItsmUpdateTool(),
    )
    for tool in builtins:
        if tool.name not in reg:
            reg.register(tool)
    return reg
