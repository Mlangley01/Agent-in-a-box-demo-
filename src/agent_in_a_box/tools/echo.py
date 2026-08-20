"""Safe demo tool — echoes text. Risk: READ."""

from __future__ import annotations

from typing import Any, Dict, Optional

from agent_in_a_box.contracts.risk import RiskClass
from agent_in_a_box.tools.base import Tool


class EchoTool(Tool):
    name = "echo"
    description = "Return the provided text unchanged (demo / connectivity check)."
    default_risk = RiskClass.READ
    default_timeout_ms = 5_000
    arguments_schema = {
        "text": {"type": "string", "description": "Text to echo", "required": True},
    }

    def validate_arguments(self, arguments: Dict[str, Any]) -> Optional[str]:
        if "text" not in arguments:
            return "missing required argument: text"
        if not isinstance(arguments.get("text"), str):
            return "text must be a string"
        return None

    def run(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        text = arguments.get("text", "")
        return {
            "stdout": text,
            "stderr": "",
            "exit_code": 0,
        }
