"""Domain event contracts for the in-process Event Bus (Phase A)."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class EventType(str, Enum):
    MANIFEST_CREATED = "ManifestCreated"
    MANIFEST_ACKNOWLEDGED = "ManifestAcknowledged"
    TOOL_REQUESTED = "ToolRequested"
    TOOL_COMPLETED = "ToolCompleted"
    TOOL_DENIED = "ToolDenied"
    APPROVAL_REQUESTED = "ApprovalRequested"
    APPROVAL_GRANTED = "ApprovalGranted"
    APPROVAL_REJECTED = "ApprovalRejected"
    CASE_OPENED = "CaseOpened"
    CASE_CLOSED = "CaseClosed"
    WORKFLOW_STATE_CHANGED = "WorkflowStateChanged"


class DomainEvent(BaseModel):
    """Envelope for all bus events — keep stable; extend payload, not top-level sprawl."""

    event_id: str = Field(..., min_length=1)
    event_type: EventType
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    case_id: Optional[str] = None
    request_id: Optional[str] = None
    actor: Optional[str] = None
    payload: Dict[str, Any] = Field(default_factory=dict)
