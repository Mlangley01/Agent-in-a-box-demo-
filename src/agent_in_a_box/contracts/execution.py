"""
Tool execution contracts — versioned request/response for the Execution Gateway.

Architecture v0.5 §6.3 / §11 (resilience):
  - idempotency_key required
  - timeout_ms optional (tool default applies if omitted)
  - manifest_hash binds the request to an acknowledged Manifest
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator

from .risk import RiskClass


class ExecutionStatus(str, Enum):
    SUCCESS = "success"
    DENIED = "denied"
    NEEDS_APPROVAL = "needs_approval"
    ERROR = "error"
    TIMEOUT = "timeout"


class ToolExecutionRequest(BaseModel):
    """Sole input shape accepted by the Execution Gateway."""

    request_id: str = Field(..., min_length=1, description="Unique id for this attempt")
    idempotency_key: str = Field(
        ...,
        min_length=1,
        description="Client-stable key so retries after timeout are safe",
    )
    case_id: Optional[str] = Field(
        default=None,
        description="Owning Case id when persistent cases exist (optional in Phase A)",
    )
    manifest_hash: str = Field(
        ...,
        min_length=1,
        description="Hash/id of the acknowledged Environment Manifest",
    )
    tool_name: str = Field(..., min_length=1)
    arguments: Dict[str, Any] = Field(default_factory=dict)
    risk_level: Optional[RiskClass] = Field(
        default=None,
        description="Claimed or pre-classified risk; Gateway may reclassify",
    )
    timeout_ms: Optional[int] = Field(
        default=None,
        ge=1,
        le=600_000,
        description="Per-request timeout override in milliseconds",
    )
    requester: str = Field(
        ...,
        min_length=1,
        description="agent_id | user_id | system",
    )
    approval_token: Optional[str] = Field(
        default=None,
        description="Present when prior sandbox/HITM approval exists",
    )

    @field_validator("tool_name")
    @classmethod
    def tool_name_stripped(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("tool_name must not be empty")
        return v


class ToolExecutionResult(BaseModel):
    """Sole output shape returned by the Execution Gateway."""

    status: ExecutionStatus
    stdout: str = ""
    stderr: str = ""
    duration_ms: int = Field(default=0, ge=0)
    exit_code: Optional[int] = None
    audit_id: Optional[str] = Field(
        default=None,
        description="Id of the audit record for this attempt",
    )
    events: List[str] = Field(
        default_factory=list,
        description="Domain event ids emitted during handling",
    )
    message: Optional[str] = Field(
        default=None,
        description="Human-readable summary (deny reason, approval needed, etc.)",
    )
    request_id: Optional[str] = None
    completed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )
