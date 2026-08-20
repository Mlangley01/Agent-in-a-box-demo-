"""Execution Gateway tests — nothing runs outside the Gateway path."""

from __future__ import annotations

import uuid
from pathlib import Path

from agent_in_a_box.contracts.execution import (
    ExecutionStatus,
    ToolExecutionRequest,
)
from agent_in_a_box.contracts.risk import RiskClass
from agent_in_a_box.control_plane.audit import AuditLogger
from agent_in_a_box.control_plane.event_bus import EventBus
from agent_in_a_box.control_plane.gateway import ExecutionGateway
from agent_in_a_box.storage.audit_store import AuditStore
from agent_in_a_box.tools.registry_bootstrap import bootstrap_builtin_tools


def _req(**kwargs) -> ToolExecutionRequest:
    base = dict(
        request_id=f"req-{uuid.uuid4().hex[:8]}",
        idempotency_key=f"idem-{uuid.uuid4().hex[:8]}",
        manifest_hash="mf-test",
        tool_name="echo",
        arguments={"text": "hello"},
        requester="test",
    )
    base.update(kwargs)
    return ToolExecutionRequest(**base)


def _gateway(tmp_path: Path) -> ExecutionGateway:
    bus = EventBus()
    store = AuditStore(base_dir=tmp_path)
    audit = AuditLogger(store=store, bus=bus)
    return ExecutionGateway(
        registry=bootstrap_builtin_tools(),
        audit=audit,
        bus=bus,
    )


def test_echo_success_via_gateway(tmp_path: Path):
    gw = _gateway(tmp_path)
    result = gw.execute(_req())
    assert result.status == ExecutionStatus.SUCCESS
    assert result.stdout == "hello"
    assert result.audit_id
    assert result.exit_code == 0


def test_unknown_tool_denied(tmp_path: Path):
    gw = _gateway(tmp_path)
    result = gw.execute(_req(tool_name="no_such_tool"))
    assert result.status == ExecutionStatus.DENIED
    assert "unknown tool" in (result.message or "")


def test_missing_manifest_denied(tmp_path: Path):
    gw = _gateway(tmp_path)
    result = gw.execute(_req(manifest_hash="  "))
    assert result.status == ExecutionStatus.DENIED


def test_idempotent_replay(tmp_path: Path):
    gw = _gateway(tmp_path)
    key = "idem-stable-1"
    r1 = gw.execute(_req(idempotency_key=key, arguments={"text": "a"}))
    r2 = gw.execute(_req(idempotency_key=key, arguments={"text": "b"}))
    assert r1.status == ExecutionStatus.SUCCESS
    assert r2.stdout == r1.stdout  # same cached result
    assert "idempotent" in (r2.message or "").lower()


def test_mutate_needs_approval(tmp_path: Path):
    """Claiming mutate without approval_token → needs_approval."""
    gw = _gateway(tmp_path)
    result = gw.execute(
        _req(
            risk_level=RiskClass.MUTATE,
            approval_token=None,
        )
    )
    assert result.status == ExecutionStatus.NEEDS_APPROVAL


def test_mutate_with_token_runs(tmp_path: Path):
    gw = _gateway(tmp_path)
    result = gw.execute(
        _req(
            risk_level=RiskClass.MUTATE,
            approval_token="EXECUTE",
        )
    )
    assert result.status == ExecutionStatus.SUCCESS
    assert result.stdout == "hello"
