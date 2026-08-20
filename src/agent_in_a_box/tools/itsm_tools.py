"""
Gateway-facing ITSM tools (mock-backed).

Risk defaults:
  search / get  → READ
  comment       → MUTATE (needs approval token in Phase A policy)
  create        → MUTATE
  update        → MUTATE
"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

from agent_in_a_box.contracts.risk import RiskClass
from agent_in_a_box.tools.base import Tool
from agent_in_a_box.tools.itsm.mock import get_shared_mock_client


def _client():
    return get_shared_mock_client()


class ItsmSearchTool(Tool):
    name = "itsm_search"
    description = "Search mock ITSM tickets by free-text query (use * for all)."
    default_risk = RiskClass.READ
    arguments_schema = {
        "query": {"type": "string", "required": True},
        "limit": {"type": "string", "required": False},
    }

    def validate_arguments(self, arguments: Dict[str, Any]) -> Optional[str]:
        if "query" not in arguments:
            return "missing required argument: query"
        return None

    def run(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        limit = int(arguments.get("limit") or 10)
        tickets = _client().search(str(arguments["query"]), limit=limit)
        payload = [t.to_dict() for t in tickets]
        return {
            "stdout": json.dumps(payload, indent=2),
            "stderr": "",
            "exit_code": 0,
            "data": payload,
        }


class ItsmGetTool(Tool):
    name = "itsm_get"
    description = "Get a single ticket by id (e.g. MOCK-1001)."
    default_risk = RiskClass.READ
    arguments_schema = {
        "ticket_id": {"type": "string", "required": True},
    }

    def validate_arguments(self, arguments: Dict[str, Any]) -> Optional[str]:
        if not arguments.get("ticket_id"):
            return "missing required argument: ticket_id"
        return None

    def run(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        ticket = _client().get(str(arguments["ticket_id"]))
        if ticket is None:
            return {
                "stdout": "",
                "stderr": f"ticket not found: {arguments['ticket_id']}",
                "exit_code": 1,
            }
        data = ticket.to_dict()
        return {
            "stdout": json.dumps(data, indent=2),
            "stderr": "",
            "exit_code": 0,
            "data": data,
        }


class ItsmCreateTool(Tool):
    name = "itsm_create"
    description = "Create a new ticket in mock ITSM (MUTATE — requires approval token)."
    default_risk = RiskClass.MUTATE
    arguments_schema = {
        "summary": {"type": "string", "required": True},
        "description": {"type": "string", "required": False},
        "priority": {"type": "string", "required": False},
        "requester": {"type": "string", "required": False},
    }

    def validate_arguments(self, arguments: Dict[str, Any]) -> Optional[str]:
        if not arguments.get("summary"):
            return "missing required argument: summary"
        return None

    def run(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        ticket = _client().create(
            summary=str(arguments["summary"]),
            description=str(arguments.get("description") or ""),
            priority=str(arguments.get("priority") or "3"),
            requester=str(arguments.get("requester") or ""),
        )
        data = ticket.to_dict()
        return {
            "stdout": json.dumps(data, indent=2),
            "stderr": "",
            "exit_code": 0,
            "data": data,
        }


class ItsmCommentTool(Tool):
    name = "itsm_comment"
    description = "Add a work note to a ticket (MUTATE — requires approval token)."
    default_risk = RiskClass.MUTATE
    arguments_schema = {
        "ticket_id": {"type": "string", "required": True},
        "note": {"type": "string", "required": True},
    }

    def validate_arguments(self, arguments: Dict[str, Any]) -> Optional[str]:
        if not arguments.get("ticket_id"):
            return "missing required argument: ticket_id"
        if not arguments.get("note"):
            return "missing required argument: note"
        return None

    def run(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        try:
            ticket = _client().comment(
                str(arguments["ticket_id"]),
                str(arguments["note"]),
            )
        except KeyError as e:
            return {"stdout": "", "stderr": str(e), "exit_code": 1}
        data = ticket.to_dict()
        return {
            "stdout": json.dumps(data, indent=2),
            "stderr": "",
            "exit_code": 0,
            "data": data,
        }


class ItsmUpdateTool(Tool):
    name = "itsm_update"
    description = "Update ticket status/priority/assignee (MUTATE — requires approval token)."
    default_risk = RiskClass.MUTATE
    arguments_schema = {
        "ticket_id": {"type": "string", "required": True},
        "status": {"type": "string", "required": False},
        "priority": {"type": "string", "required": False},
        "assignee": {"type": "string", "required": False},
    }

    def validate_arguments(self, arguments: Dict[str, Any]) -> Optional[str]:
        if not arguments.get("ticket_id"):
            return "missing required argument: ticket_id"
        return None

    def run(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        try:
            ticket = _client().update(
                str(arguments["ticket_id"]),
                status=arguments.get("status"),
                priority=arguments.get("priority"),
                assignee=arguments.get("assignee"),
            )
        except KeyError as e:
            return {"stdout": "", "stderr": str(e), "exit_code": 1}
        data = ticket.to_dict()
        return {
            "stdout": json.dumps(data, indent=2),
            "stderr": "",
            "exit_code": 0,
            "data": data,
        }
