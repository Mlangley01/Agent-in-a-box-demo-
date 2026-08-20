"""Control plane — trusted core (Phase A).

Import submodules directly to avoid circular imports, e.g.:
  from agent_in_a_box.control_plane.gateway import build_default_gateway
"""

__all__ = [
    "EventBus",
    "AuditLogger",
    "ToolRegistry",
    "RiskClassifier",
    "PolicyEngine",
    "ExecutionGateway",
    "build_default_gateway",
]


def __getattr__(name: str):
    if name == "EventBus":
        from .event_bus import EventBus
        return EventBus
    if name == "AuditLogger":
        from .audit import AuditLogger
        return AuditLogger
    if name == "ToolRegistry":
        from .registry import ToolRegistry
        return ToolRegistry
    if name == "RiskClassifier":
        from .risk import RiskClassifier
        return RiskClassifier
    if name == "PolicyEngine":
        from .policy import PolicyEngine
        return PolicyEngine
    if name == "ExecutionGateway":
        from .gateway import ExecutionGateway
        return ExecutionGateway
    if name == "build_default_gateway":
        from .gateway import build_default_gateway
        return build_default_gateway
    raise AttributeError(name)
