"""
Audit logger — structured records for every significant control-plane action.

Emits optional DomainEvents and always persists via AuditStore.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from agent_in_a_box.contracts.events import DomainEvent, EventType
from agent_in_a_box.control_plane.event_bus import EventBus
from agent_in_a_box.storage.audit_store import AuditStore


class AuditLogger:
    def __init__(
        self,
        store: Optional[AuditStore] = None,
        bus: Optional[EventBus] = None,
    ) -> None:
        self.store = store or AuditStore()
        self.bus = bus

    def record(
        self,
        action: str,
        *,
        request_id: Optional[str] = None,
        case_id: Optional[str] = None,
        actor: Optional[str] = None,
        tool_name: Optional[str] = None,
        status: Optional[str] = None,
        detail: Optional[Dict[str, Any]] = None,
        event_type: Optional[EventType] = None,
    ) -> str:
        """
        Persist an audit entry. Returns audit_id.
        Never logs raw secrets — callers must redact before passing detail.
        """
        audit_id = f"aud-{uuid.uuid4().hex[:12]}"
        record: Dict[str, Any] = {
            "audit_id": audit_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "action": action,
            "request_id": request_id,
            "case_id": case_id,
            "actor": actor,
            "tool_name": tool_name,
            "status": status,
            "detail": detail or {},
        }
        self.store.append(record)

        if self.bus is not None and event_type is not None:
            self.bus.publish(
                DomainEvent(
                    event_id=f"ev-{uuid.uuid4().hex[:12]}",
                    event_type=event_type,
                    case_id=case_id,
                    request_id=request_id,
                    actor=actor,
                    payload={
                        "audit_id": audit_id,
                        "action": action,
                        "tool_name": tool_name,
                        "status": status,
                    },
                )
            )
        return audit_id
