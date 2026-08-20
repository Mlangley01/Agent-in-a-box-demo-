"""
Tool protocol — every tool declares name, schema, default risk, and run().

Tools must not be invoked directly by the agent. Only the Execution Gateway
calls run() after registry lookup + risk + policy + audit.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from agent_in_a_box.contracts.risk import RiskClass


class Tool(ABC):
    """Base class for built-in (and later plugin) tools."""

    name: str
    description: str = ""
    default_risk: RiskClass = RiskClass.READ
    # JSON-schema-like argument description for humans / future validation
    arguments_schema: Dict[str, Any] = {}
    # Soft timeout default (ms); Gateway may override via request.timeout_ms
    default_timeout_ms: int = 10_000

    @abstractmethod
    def run(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the tool.

        Return a dict with at least:
          - stdout: str
          - stderr: str (optional)
          - exit_code: int (0 = success)
        """
        raise NotImplementedError

    def validate_arguments(self, arguments: Dict[str, Any]) -> Optional[str]:
        """
        Return an error message if arguments are invalid, else None.
        Override for stricter checks.
        """
        return None
