"""
Policy Engine stub (Phase A).

Returns allow | warn | deny. Full OPA integration is later; this enforces
structural rules that must not depend on the LLM:
  - unknown tools already rejected by registry
  - empty manifest_hash → deny
  - senior without approval_token → needs HITM (warn/deny path via Gateway)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional

from agent_in_a_box.contracts.execution import ToolExecutionRequest
from agent_in_a_box.contracts.risk import RiskClass


class PolicyVerdictKind(str, Enum):
    ALLOW = "allow"
    WARN = "warn"
    DENY = "deny"


@dataclass
class PolicyVerdict:
    verdict: PolicyVerdictKind
    rationale: str = ""
    policy_ids: List[str] = field(default_factory=list)


class PolicyEngine:
    """
    Phase A stub — deterministic structural policy only.
    Fail-safe: ambiguous senior without approval → warn (Gateway maps to needs_approval).
    """

    def evaluate(
        self,
        request: ToolExecutionRequest,
        risk: RiskClass,
    ) -> PolicyVerdict:
        if not request.manifest_hash or not request.manifest_hash.strip():
            return PolicyVerdict(
                verdict=PolicyVerdictKind.DENY,
                rationale="manifest_hash is required (no acknowledged Manifest)",
                policy_ids=["POL-MANIFEST-001"],
            )

        if not request.idempotency_key or not request.idempotency_key.strip():
            return PolicyVerdict(
                verdict=PolicyVerdictKind.DENY,
                rationale="idempotency_key is required",
                policy_ids=["POL-IDEM-001"],
            )

        if risk == RiskClass.SENIOR and not request.approval_token:
            return PolicyVerdict(
                verdict=PolicyVerdictKind.WARN,
                rationale="senior risk requires HITM approval_token",
                policy_ids=["POL-HITM-001"],
            )

        if risk == RiskClass.MUTATE and not request.approval_token:
            return PolicyVerdict(
                verdict=PolicyVerdictKind.WARN,
                rationale="mutate risk requires sandbox EXECUTE approval_token",
                policy_ids=["POL-SANDBOX-001"],
            )

        return PolicyVerdict(
            verdict=PolicyVerdictKind.ALLOW,
            rationale="structural policy checks passed",
            policy_ids=["POL-DEFAULT-ALLOW"],
        )
