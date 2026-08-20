"""
Risk Classifier (Phase A).

Assigns RiskClass to a request. Prefer tool.default_risk; allow request override
only if it does not *lower* the tool's declared risk without policy (Phase A:
request may set higher risk, not lower).
"""

from __future__ import annotations

from agent_in_a_box.contracts.execution import ToolExecutionRequest
from agent_in_a_box.contracts.risk import RiskClass
from agent_in_a_box.tools.base import Tool

_ORDER = {
    RiskClass.READ: 0,
    RiskClass.PLAN: 1,
    RiskClass.MUTATE: 2,
    RiskClass.SENIOR: 3,
}


class RiskClassifier:
    def classify(self, request: ToolExecutionRequest, tool: Tool) -> RiskClass:
        base = tool.default_risk
        claimed = request.risk_level
        if claimed is None:
            return base
        # Never allow a client to downgrade risk below the tool default
        if _ORDER[claimed] < _ORDER[base]:
            return base
        return claimed

    def requires_sandbox(self, risk: RiskClass) -> bool:
        return risk in (RiskClass.MUTATE, RiskClass.SENIOR)

    def requires_hitm(self, risk: RiskClass) -> bool:
        return risk == RiskClass.SENIOR
