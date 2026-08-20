"""Dispatch playbooks by id."""

from __future__ import annotations

from typing import Callable

from .horizon_reg import HORIZON_REG_PLAYBOOK, run_horizon_reg_playbook

PLAYBOOKS = {
    HORIZON_REG_PLAYBOOK["id"]: run_horizon_reg_playbook,
    "horizon-reg": run_horizon_reg_playbook,
    "horizon_reg": run_horizon_reg_playbook,
}


def list_playbooks() -> list[str]:
    return sorted({HORIZON_REG_PLAYBOOK["id"], "horizon-reg"})


def run_playbook(playbook_id: str, execute_tool_fn: Callable) -> str:
    key = playbook_id.strip().lower()
    fn = PLAYBOOKS.get(key)
    if fn is None:
        known = ", ".join(list_playbooks())
        return f"Unknown playbook `{playbook_id}`. Known: {known}"
    return fn(execute_tool_fn)
