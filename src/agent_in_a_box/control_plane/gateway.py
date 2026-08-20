"""
Execution Gateway — sole path for tool execution (Phase A).

Flow:
  request → registry → risk → policy → audit → (run | deny | needs_approval)
  → result + events

Architecture v0.5: clients (CLI, agent, later API) never call tools directly.
"""

from __future__ import annotations

import time
import uuid
from typing import Dict, Optional

from agent_in_a_box.contracts.events import EventType
from agent_in_a_box.contracts.execution import (
    ExecutionStatus,
    ToolExecutionRequest,
    ToolExecutionResult,
)
from agent_in_a_box.contracts.risk import RiskClass
from agent_in_a_box.control_plane.audit import AuditLogger
from agent_in_a_box.control_plane.event_bus import EventBus
from agent_in_a_box.control_plane.policy import PolicyEngine, PolicyVerdictKind
from agent_in_a_box.control_plane.registry import ToolRegistry
from agent_in_a_box.control_plane.risk import RiskClassifier
from agent_in_a_box.tools.registry_bootstrap import bootstrap_builtin_tools


class ExecutionGateway:
    def __init__(
        self,
        registry: Optional[ToolRegistry] = None,
        risk: Optional[RiskClassifier] = None,
        policy: Optional[PolicyEngine] = None,
        audit: Optional[AuditLogger] = None,
        bus: Optional[EventBus] = None,
    ) -> None:
        self.bus = bus or EventBus()
        self.registry = registry or bootstrap_builtin_tools()
        self.risk = risk or RiskClassifier()
        self.policy = policy or PolicyEngine()
        self.audit = audit or AuditLogger(bus=self.bus)
        # idempotency_key -> last result (Phase A in-memory only)
        self._idempotency_cache: Dict[str, ToolExecutionResult] = {}

    def execute(self, request: ToolExecutionRequest) -> ToolExecutionResult:
        started = time.perf_counter()

        # Idempotent replay
        cached = self._idempotency_cache.get(request.idempotency_key)
        if cached is not None:
            return cached.model_copy(
                update={"message": (cached.message or "") + " [idempotent replay]"}
            )

        self.audit.record(
            "tool_requested",
            request_id=request.request_id,
            case_id=request.case_id,
            actor=request.requester,
            tool_name=request.tool_name,
            status="requested",
            detail={"arguments_keys": list(request.arguments.keys())},
            event_type=EventType.TOOL_REQUESTED,
        )

        # Registry
        tool = self.registry.get(request.tool_name)
        if tool is None:
            return self._finish(
                request,
                started,
                status=ExecutionStatus.DENIED,
                message=f"unknown tool: {request.tool_name}",
                event_type=EventType.TOOL_DENIED,
            )

        # Arguments
        arg_error = tool.validate_arguments(request.arguments)
        if arg_error:
            return self._finish(
                request,
                started,
                status=ExecutionStatus.DENIED,
                message=arg_error,
                event_type=EventType.TOOL_DENIED,
                tool_name=tool.name,
            )

        # Risk
        risk = self.risk.classify(request, tool)

        # Policy
        verdict = self.policy.evaluate(request, risk)
        if verdict.verdict == PolicyVerdictKind.DENY:
            return self._finish(
                request,
                started,
                status=ExecutionStatus.DENIED,
                message=verdict.rationale,
                event_type=EventType.TOOL_DENIED,
                tool_name=tool.name,
                detail={"policy_ids": verdict.policy_ids, "risk": risk.value},
            )

        if verdict.verdict == PolicyVerdictKind.WARN:
            # Phase A: warn + missing approval → needs_approval (do not run)
            if not request.approval_token:
                return self._finish(
                    request,
                    started,
                    status=ExecutionStatus.NEEDS_APPROVAL,
                    message=verdict.rationale,
                    event_type=EventType.APPROVAL_REQUESTED,
                    tool_name=tool.name,
                    detail={"policy_ids": verdict.policy_ids, "risk": risk.value},
                )

        # Execute
        timeout_ms = request.timeout_ms or tool.default_timeout_ms
        try:
            # Phase A: cooperative timeout not enforced inside tool; recorded for contract
            out = tool.run(request.arguments)
        except Exception as exc:
            return self._finish(
                request,
                started,
                status=ExecutionStatus.ERROR,
                message=str(exc),
                event_type=EventType.TOOL_COMPLETED,
                tool_name=tool.name,
                stderr=str(exc),
                exit_code=1,
                detail={"risk": risk.value, "timeout_ms": timeout_ms},
            )

        stdout = str(out.get("stdout", ""))
        stderr = str(out.get("stderr", ""))
        exit_code = int(out.get("exit_code", 0))
        status = (
            ExecutionStatus.SUCCESS if exit_code == 0 else ExecutionStatus.ERROR
        )

        result = self._finish(
            request,
            started,
            status=status,
            message="ok" if status == ExecutionStatus.SUCCESS else "tool returned non-zero",
            event_type=EventType.TOOL_COMPLETED,
            tool_name=tool.name,
            stdout=stdout,
            stderr=stderr,
            exit_code=exit_code,
            detail={"risk": risk.value, "timeout_ms": timeout_ms},
        )
        return result

    def _finish(
        self,
        request: ToolExecutionRequest,
        started: float,
        *,
        status: ExecutionStatus,
        message: str,
        event_type: EventType,
        tool_name: Optional[str] = None,
        stdout: str = "",
        stderr: str = "",
        exit_code: Optional[int] = None,
        detail: Optional[dict] = None,
    ) -> ToolExecutionResult:
        duration_ms = int((time.perf_counter() - started) * 1000)
        audit_id = self.audit.record(
            "tool_finished",
            request_id=request.request_id,
            case_id=request.case_id,
            actor=request.requester,
            tool_name=tool_name or request.tool_name,
            status=status.value,
            detail={
                "message": message,
                **(detail or {}),
            },
            event_type=event_type,
        )
        result = ToolExecutionResult(
            status=status,
            stdout=stdout,
            stderr=stderr,
            duration_ms=duration_ms,
            exit_code=exit_code,
            audit_id=audit_id,
            events=[],
            message=message,
            request_id=request.request_id,
        )
        # Cache successful and terminal denials for idempotency (not in-flight approval)
        if status in (
            ExecutionStatus.SUCCESS,
            ExecutionStatus.DENIED,
            ExecutionStatus.ERROR,
        ):
            self._idempotency_cache[request.idempotency_key] = result
        return result


def build_default_gateway() -> ExecutionGateway:
    """Convenience: bus + audit + built-in tools."""
    bus = EventBus()
    audit = AuditLogger(bus=bus)
    registry = bootstrap_builtin_tools()
    return ExecutionGateway(
        registry=registry,
        audit=audit,
        bus=bus,
    )
