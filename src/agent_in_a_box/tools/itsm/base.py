"""
Portable ITSM client interface.

Real adapters (ServiceNow, Jira SM, Freshservice) implement the same methods.
Gateway tools call the client — they never hold vendor SDKs directly in Phase A.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


@dataclass
class Ticket:
    id: str
    summary: str
    description: str = ""
    status: str = "new"
    priority: str = "3"
    requester: str = ""
    assignee: str = ""
    work_notes: List[str] = field(default_factory=list)
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    updated_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "summary": self.summary,
            "description": self.description,
            "status": self.status,
            "priority": self.priority,
            "requester": self.requester,
            "assignee": self.assignee,
            "work_notes": list(self.work_notes),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            **self.extra,
        }


class ItsmClient(ABC):
    """Minimal incident/request surface for 1st/2nd line support."""

    name: str = "itsm"

    @abstractmethod
    def search(self, query: str, limit: int = 10) -> List[Ticket]:
        ...

    @abstractmethod
    def get(self, ticket_id: str) -> Optional[Ticket]:
        ...

    @abstractmethod
    def create(
        self,
        summary: str,
        description: str = "",
        priority: str = "3",
        requester: str = "",
    ) -> Ticket:
        ...

    @abstractmethod
    def comment(self, ticket_id: str, note: str) -> Ticket:
        ...

    @abstractmethod
    def update(
        self,
        ticket_id: str,
        *,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        assignee: Optional[str] = None,
    ) -> Ticket:
        ...
