"""
Pydantic schema for agent_config.yaml validation.
"""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field, field_validator, ConfigDict


class ITSMConfig(BaseModel):
    """ITSM / ticketing system declaration."""

    model_config = ConfigDict(extra="forbid")

    name: Optional[str] = Field(
        default=None,
        description="Name of the ITSM system, e.g. ServiceNow, Jira Service Management",
    )
    capabilities: List[str] = Field(
        default_factory=list,
        description="Supported operations: create, update, search, close, attach, etc.",
    )
    notes: Optional[str] = Field(
        default=None,
        description="Free-text notes about the ITSM connection",
    )

    @field_validator("capabilities", mode="before")
    @classmethod
    def ensure_list(cls, v):
        if v is None:
            return []
        return v


class AgentConfig(BaseModel):
    """
    Schema for agent_config.yaml

    All fields are optional. Missing fields fall back to safe defaults.
    Unknown top-level keys are rejected (extra = forbid).
    """

    model_config = ConfigDict(extra="forbid")

    environment_name: Optional[str] = Field(
        default=None,
        description="Human-friendly name for this environment (lab, production, customer-x, ...)",
    )
    itsm: ITSMConfig = Field(default_factory=ITSMConfig)
    knowledge_sources: List[str] = Field(
        default_factory=list,
        description="Extra knowledge bases or documentation portals",
    )
    known_iac_tools: List[str] = Field(
        default_factory=list,
        description="IaC tools to declare even if not found on PATH",
    )
    known_policy_engines: List[str] = Field(
        default_factory=list,
        description="Policy engines / scanners to declare even if not found on PATH",
    )
    recommended_operating_mode: Optional[str] = Field(
        default=None,
        description="Override the auto-detected recommended operating mode",
    )

    @field_validator(
        "knowledge_sources",
        "known_iac_tools",
        "known_policy_engines",
        mode="before",
    )
    @classmethod
    def ensure_str_list(cls, v):
        if v is None:
            return []
        if not isinstance(v, list):
            raise ValueError("must be a list of strings")
        # Filter out null/None entries that can appear from YAML comments
        return [str(item) for item in v if item is not None]

    def to_runtime_dict(self) -> dict:
        """Convert to the plain dict shape expected by the rest of the codebase."""
        data = self.model_dump()
        return data
