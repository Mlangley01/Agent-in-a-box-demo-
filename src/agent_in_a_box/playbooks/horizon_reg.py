"""
Playbook: triage-horizon-reg

Purpose (SME / 1st–2nd line):
  Structured triage when a user cannot register a handset or softphone on
  Horizon (cloud phone). No live Horizon API required — checklist + mock ITSM.

Outcome:
  - Operator sees a clear checklist and likely causes
  - Optional mock ticket for tracking (MUTATE → needs EXECUTE approval)
  - Related tickets surfaced via itsm_search
"""

from __future__ import annotations

from typing import Any, Dict, List

# ---------------------------------------------------------------------------
# Playbook definition (documentation + machine-readable steps)
# ---------------------------------------------------------------------------

HORIZON_REG_PLAYBOOK: Dict[str, Any] = {
    "id": "triage-horizon-reg",
    "title": "Horizon registration failure",
    "summary": (
        "User cannot register handset/softphone on Horizon after login, "
        "password reset, or network change."
    ),
    "audience": "1st / 2nd line",
    "systems": ["Horizon", "SBC/connectivity", "ITSM"],
    "risk_ceiling": "mutate",  # may create ticket; no silent prod changes
    "checklist": [
        {
            "step": 1,
            "title": "Confirm symptom",
            "actions": [
                "Exact error message (e.g. registration timeout, 403, auth failed)",
                "Softphone vs desk handset vs mobile app",
                "One user or whole site",
                "Started after password reset / VLAN change / firewall change?",
            ],
        },
        {
            "step": 2,
            "title": "Account & licence",
            "actions": [
                "User enabled in Horizon / identity source",
                "Extension and device assigned",
                "Licence / device count not exceeded",
            ],
        },
        {
            "step": 3,
            "title": "Credentials",
            "actions": [
                "Password recently reset? Re-login to portal and softphone",
                "SSO vs local auth — correct IdP",
                "No locked account / MFA block",
            ],
        },
        {
            "step": 4,
            "title": "Network path",
            "actions": [
                "Client network allows SIP/TLS and required Horizon hostnames",
                "Split tunnel / VPN not dropping voice signalling",
                "Site firewall changes or SBC reachability (2nd line)",
            ],
        },
        {
            "step": 5,
            "title": "Device / client",
            "actions": [
                "Softphone version supported",
                "Reinstall profile / re-provision device",
                "Test second device on same account if available",
            ],
        },
        {
            "step": 6,
            "title": "Escalate if needed",
            "actions": [
                "Whole-site or SBC symptoms → 2nd line / field",
                "Platform outage → vendor status + major incident process",
                "Keep customer updated; log notes on ticket",
            ],
        },
    ],
    "likely_causes": [
        "Stale softphone credentials after password reset",
        "Missing device/extension assignment",
        "Firewall / VPN blocking registration path",
        "Licence or user disabled in Horizon",
        "Site SBC or connectivity fault (multi-user)",
    ],
    # Tool steps executed by the runner (via Gateway only)
    "tool_plan": [
        {
            "id": "search_related",
            "tool": "itsm_search",
            "arguments": {"query": "Horizon registration", "limit": "5"},
            "risk": None,  # tool default READ
            "required": False,
            "description": "Find related tickets in ITSM (mock or live later)",
        },
        {
            "id": "open_ticket",
            "tool": "itsm_create",
            "arguments": {
                "summary": "Horizon registration failure — triage",
                "description": (
                    "Playbook triage-horizon-reg started. "
                    "Checklist: symptom, account, credentials, network, device."
                ),
                "priority": "3",
            },
            "risk": "mutate",
            "required": False,
            "needs_approval": True,
            "description": "Open tracking ticket (requires EXECUTE)",
        },
    ],
}


def format_checklist_markdown(playbook: Dict[str, Any] | None = None) -> str:
    pb = playbook or HORIZON_REG_PLAYBOOK
    lines: List[str] = [
        f"# Playbook: {pb['title']}",
        "",
        f"**ID:** `{pb['id']}`  ",
        f"**Summary:** {pb['summary']}",
        "",
        "## Likely causes",
    ]
    for c in pb["likely_causes"]:
        lines.append(f"- {c}")
    lines.extend(["", "## Checklist"])
    for item in pb["checklist"]:
        lines.append(f"### {item['step']}. {item['title']}")
        for a in item["actions"]:
            lines.append(f"- [ ] {a}")
        lines.append("")
    lines.append("## Next")
    lines.append(
        "Complete checklist with the customer. "
        "Use related tickets below. "
        "Create a ticket only if you need tracking (will ask for **EXECUTE**)."
    )
    return "\n".join(lines)


def run_horizon_reg_playbook(execute_tool_fn) -> str:
    """
    execute_tool_fn(tool_name, arguments, risk_level=None, approval_token=None)
      -> object with .status .stdout .message (ToolExecutionResult-like)
    """
    from agent_in_a_box.contracts.risk import RiskClass

    parts: List[str] = [format_checklist_markdown()]

    # 1) Search related (READ — should auto-run)
    parts.append("\n---\n## Related tickets (`itsm_search`)\n")
    search = execute_tool_fn(
        "itsm_search",
        {"query": "Horizon", "limit": "5"},
    )
    parts.append(f"**Status:** `{search.status.value}`")
    if search.stdout:
        parts.append(f"\n```json\n{search.stdout}\n```")
    if search.message:
        parts.append(f"_{search.message}_")

    # 2) Offer ticket create — attempt without token; surface needs_approval
    parts.append("\n---\n## Tracking ticket (`itsm_create`)\n")
    create = execute_tool_fn(
        "itsm_create",
        {
            "summary": "Horizon registration failure — triage",
            "description": (
                "Playbook triage-horizon-reg. "
                "Symptoms/account/credentials/network/device checklist in progress."
            ),
            "priority": "3",
        },
        RiskClass.MUTATE,
    )
    parts.append(f"**Status:** `{create.status.value}`")
    if create.status.value == "needs_approval":
        parts.append(
            "\nTicket **not** created yet — policy requires approval.\n"
            "Type **EXECUTE** to create the mock ticket, or **REJECT** to skip."
        )
    elif create.stdout:
        parts.append(f"\n```json\n{create.stdout}\n```")
    if create.message:
        parts.append(f"_{create.message}_")

    parts.append(
        "\n---\n_Playbook finished guidance. Tools ran only via Execution Gateway._"
    )
    return "\n".join(parts)
