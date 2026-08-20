"""Read-only runtime facts. Risk: READ."""

from __future__ import annotations

import platform
import sys
from typing import Any, Dict, Optional

from agent_in_a_box.contracts.risk import RiskClass
from agent_in_a_box.tools.base import Tool


class SystemInfoTool(Tool):
    name = "system_info"
    description = "Return basic read-only runtime information (OS, Python, arch)."
    default_risk = RiskClass.READ
    default_timeout_ms = 5_000
    arguments_schema = {}

    def validate_arguments(self, arguments: Dict[str, Any]) -> Optional[str]:
        return None

    def run(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        info = {
            "os": platform.system(),
            "os_release": platform.release(),
            "python": sys.version.split()[0],
            "architecture": platform.machine(),
        }
        lines = [f"{k}: {v}" for k, v in info.items()]
        return {
            "stdout": "\n".join(lines),
            "stderr": "",
            "exit_code": 0,
            "data": info,
        }
