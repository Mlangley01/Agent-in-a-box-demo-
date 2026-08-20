"""Risk classification contract (Phase A)."""

from __future__ import annotations

from enum import Enum


class RiskClass(str, Enum):
    """
    Coarse risk class for a tool invocation.

    Maps to gates (Architecture v0.5):
      read   → usually none
      plan   → optional review / sandbox
      mutate → sandbox EXECUTE
      senior → sandbox + HITM OK
    """

    READ = "read"
    PLAN = "plan"
    MUTATE = "mutate"
    SENIOR = "senior"
