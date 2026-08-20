"""
In-memory mock ITSM — offline lab / demo without a real tenant.

Shared singleton so create → search → get share state within one process.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Optional
from threading import Lock

from .base import ItsmClient, Ticket


class MockItsmClient(ItsmClient):
    name = "mock-itsm"

    def __init__(self) -> None:
        self._tickets: Dict[str, Ticket] = {}
        self._seq = 1000
        self._lock = Lock()
        # Seed a couple of sample tickets for discovery demos
        self._seed()

    def _seed(self) -> None:
        t1 = self._new_id()
        self._tickets[t1] = Ticket(
            id=t1,
            summary="Cannot register handset on Horizon",
            description="User reports softphone fails registration after password reset.",
            status="in_progress",
            priority="2",
            requester="user@example.com",
            assignee="2nd-line",
            work_notes=["Initial triage: check SBC reachability."],
        )
        t2 = self._new_id()
        self._tickets[t2] = Ticket(
            id=t2,
            summary="Site VPN tunnel flapping",
            description="Branch router logs show IKE renegotiation every 15 minutes.",
            status="new",
            priority="1",
            requester="noc@example.com",
        )

    def _new_id(self) -> str:
        self._seq += 1
        return f"MOCK-{self._seq}"

    def _touch(self, ticket: Ticket) -> None:
        ticket.updated_at = datetime.now(timezone.utc).isoformat()

    def search(self, query: str, limit: int = 10) -> List[Ticket]:
        q = (query or "").strip().lower()
        with self._lock:
            if not q or q == "*":
                results = list(self._tickets.values())
            else:
                results = []
                for t in self._tickets.values():
                    blob = f"{t.id} {t.summary} {t.description} {t.status} {t.requester}".lower()
                    if q in blob:
                        results.append(t)
            results.sort(key=lambda t: t.updated_at, reverse=True)
            return results[: max(1, min(limit, 50))]

    def get(self, ticket_id: str) -> Optional[Ticket]:
        with self._lock:
            return self._tickets.get(ticket_id)

    def create(
        self,
        summary: str,
        description: str = "",
        priority: str = "3",
        requester: str = "",
    ) -> Ticket:
        if not summary or not summary.strip():
            raise ValueError("summary is required")
        with self._lock:
            tid = self._new_id()
            ticket = Ticket(
                id=tid,
                summary=summary.strip(),
                description=description or "",
                status="new",
                priority=str(priority or "3"),
                requester=requester or "",
            )
            self._tickets[tid] = ticket
            return ticket

    def comment(self, ticket_id: str, note: str) -> Ticket:
        if not note or not note.strip():
            raise ValueError("note is required")
        with self._lock:
            ticket = self._tickets.get(ticket_id)
            if ticket is None:
                raise KeyError(f"ticket not found: {ticket_id}")
            ticket.work_notes.append(note.strip())
            self._touch(ticket)
            return ticket

    def update(
        self,
        ticket_id: str,
        *,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        assignee: Optional[str] = None,
    ) -> Ticket:
        with self._lock:
            ticket = self._tickets.get(ticket_id)
            if ticket is None:
                raise KeyError(f"ticket not found: {ticket_id}")
            if status is not None:
                ticket.status = status
            if priority is not None:
                ticket.priority = str(priority)
            if assignee is not None:
                ticket.assignee = assignee
            self._touch(ticket)
            return ticket


_SHARED: Optional[MockItsmClient] = None
_SHARED_LOCK = Lock()


def get_shared_mock_client() -> MockItsmClient:
    global _SHARED
    with _SHARED_LOCK:
        if _SHARED is None:
            _SHARED = MockItsmClient()
        return _SHARED
