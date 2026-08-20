"""Audit + event bus tests — Phase A."""

from __future__ import annotations

from pathlib import Path

from agent_in_a_box.contracts.events import DomainEvent, EventType
from agent_in_a_box.control_plane.audit import AuditLogger
from agent_in_a_box.control_plane.event_bus import EventBus
from agent_in_a_box.storage.audit_store import AuditStore


def test_event_bus_publish_subscribe():
    bus = EventBus()
    seen = []

    bus.subscribe(EventType.TOOL_REQUESTED, lambda e: seen.append(e.event_type))
    bus.publish(
        DomainEvent(
            event_id="ev-1",
            event_type=EventType.TOOL_REQUESTED,
            payload={"tool_name": "echo"},
        )
    )
    assert seen == [EventType.TOOL_REQUESTED]
    assert len(bus.history()) == 1


def test_audit_store_append_and_read(tmp_path: Path):
    store = AuditStore(base_dir=tmp_path)
    aid = store.append({"action": "test", "status": "ok"})
    records = list(store.iter_records())
    assert len(records) == 1
    assert records[0]["audit_id"] == aid
    assert records[0]["action"] == "test"


def test_audit_logger_writes_and_emits(tmp_path: Path):
    bus = EventBus()
    store = AuditStore(base_dir=tmp_path)
    logger = AuditLogger(store=store, bus=bus)

    audit_id = logger.record(
        "tool_denied",
        request_id="req-1",
        actor="demo",
        tool_name="echo",
        status="denied",
        event_type=EventType.TOOL_DENIED,
    )
    assert audit_id.startswith("aud-")
    assert list(store.iter_records())
    assert any(e.event_type == EventType.TOOL_DENIED for e in bus.history())
