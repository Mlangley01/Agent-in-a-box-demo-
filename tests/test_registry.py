"""Tool registry + echo tool tests — Phase A."""

from __future__ import annotations

import pytest

from agent_in_a_box.contracts.risk import RiskClass
from agent_in_a_box.control_plane.registry import ToolRegistry
from agent_in_a_box.tools.echo import EchoTool
from agent_in_a_box.tools.registry_bootstrap import bootstrap_builtin_tools


def test_register_and_get_echo():
    reg = ToolRegistry()
    reg.register(EchoTool())
    tool = reg.requires("echo")
    assert tool.name == "echo"
    assert tool.default_risk == RiskClass.READ
    assert "echo" in reg
    assert reg.list_tools() == ["echo"]


def test_duplicate_register_raises():
    reg = ToolRegistry()
    reg.register(EchoTool())
    with pytest.raises(ValueError, match="already registered"):
        reg.register(EchoTool())


def test_unknown_tool_raises():
    reg = ToolRegistry()
    with pytest.raises(KeyError, match="unknown tool"):
        reg.requires("nope")


def test_echo_run():
    tool = EchoTool()
    assert tool.validate_arguments({}) == "missing required argument: text"
    out = tool.run({"text": "hello"})
    assert out["stdout"] == "hello"
    assert out["exit_code"] == 0


def test_bootstrap_builtins():
    reg = bootstrap_builtin_tools()
    assert "echo" in reg
    assert "system_info" in reg
    # idempotent second call on same registry
    bootstrap_builtin_tools(reg)
    assert len(reg) == 2
