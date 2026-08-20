"""Contract validation tests — Phase A."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from agent_in_a_box.contracts import (
    ToolExecutionRequest,
    ToolExecutionResult,
    ExecutionStatus,
    RiskClass,
    DomainEvent,
    EventType,
)


def test_request_requires_idempotency_and_manifest():
    req = ToolExecutionRequest(
        request_id="req-1",
        idempotency_key="idem-1",
        manifest_hash="mf-abc",
        tool_name="echo",
        arguments={"text": "hi"},
        requester="demo-agent",
    )
    assert req.tool_name == "echo"
    assert req.timeout_ms is None
    assert req.risk_level is None


def test_request_rejects_empty_tool_name():
    with pytest.raises(ValidationError):
        ToolExecutionRequest(
            request_id="req-1",
            idempotency_key="idem-1",
            manifest_hash="mf-abc",
            tool_name="   ",
            requester="demo-agent",
        )


def test_result_status_enum():
    res = ToolExecutionResult(
        status=ExecutionStatus.DENIED,
        message="policy deny",
        audit_id="aud-1",
    )
    assert res.status == ExecutionStatus.DENIED
    assert res.duration_ms == 0


def test_risk_class_values():
    assert RiskClass.SENIOR.value == "senior"
    assert RiskClass.READ.value == "read"


def test_domain_event():
    ev = DomainEvent(
        event_id="ev-1",
        event_type=EventType.TOOL_REQUESTED,
        request_id="req-1",
        actor="demo-agent",
        payload={"tool_name": "echo"},
    )
    assert ev.event_type == EventType.TOOL_REQUESTED
