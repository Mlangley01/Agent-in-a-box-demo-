"""
Environment discovery and realistic Manifest generation.
Supports optional configuration via agent_config.yaml or environment variables.
Config files are validated against a Pydantic schema.
"""

from __future__ import annotations

import os
import platform
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from pydantic import ValidationError

from .config_schema import AgentConfig, ITSMConfig


# -------------------------------------------------
# Optional configuration + schema validation
# -------------------------------------------------

def _default_runtime_config() -> Dict[str, Any]:
    """Safe defaults used when no config file is present or validation fails."""
    return {
        "itsm": {
            "name": None,
            "capabilities": [],
            "notes": None,
        },
        "knowledge_sources": [],
        "known_iac_tools": [],
        "known_policy_engines": [],
        "environment_name": None,
        "recommended_operating_mode": None,
    }


def load_optional_config() -> Dict[str, Any]:
    """
    Load and validate optional agent_config.yaml.

    Search order:
      1. ./agent_config.yaml
      2. ./agent_config.yml
      3. ~/.agent-in-a-box/config.yaml
      4. project-root/agent_config.yaml (relative to package)

    On success the validated config is returned.
    On validation or parse failure the agent continues with defaults and
    records the error under `_config_error` so it appears in the Manifest.
    """
    config = _default_runtime_config()

    candidates = [
        Path("agent_config.yaml"),
        Path("agent_config.yml"),
        Path.home() / ".agent-in-a-box" / "config.yaml",
        Path(__file__).resolve().parent.parent.parent / "agent_config.yaml",
    ]

    for path in candidates:
        if not path.exists():
            continue

        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = yaml.safe_load(f)

            if raw is None:
                raw = {}

            if not isinstance(raw, dict):
                raise ValueError(
                    f"Config root must be a mapping/object, got {type(raw).__name__}"
                )

            # Validate against Pydantic schema
            validated = AgentConfig.model_validate(raw)
            config = validated.to_runtime_dict()
            config["_config_source"] = str(path.resolve())
            config["_config_valid"] = True
            return _apply_env_overrides(config)

        except ValidationError as e:
            # Pretty, human-readable validation errors
            error_lines = []
            for err in e.errors():
                loc = " → ".join(str(x) for x in err["loc"])
                error_lines.append(f"  • {loc}: {err['msg']}")
            config["_config_error"] = (
                f"Schema validation failed for {path}:\n" + "\n".join(error_lines)
            )
            config["_config_source"] = str(path.resolve())
            config["_config_valid"] = False
            return _apply_env_overrides(config)

        except Exception as e:
            config["_config_error"] = f"Failed to load {path}: {e}"
            config["_config_source"] = str(path.resolve())
            config["_config_valid"] = False
            return _apply_env_overrides(config)

    # No config file found
    config["_config_source"] = "defaults + env"
    config["_config_valid"] = True
    return _apply_env_overrides(config)


def _apply_env_overrides(config: Dict[str, Any]) -> Dict[str, Any]:
    """Apply simple environment-variable overrides after file loading."""
    if os.getenv("AGENT_ITSM_NAME"):
        if "itsm" not in config or not isinstance(config["itsm"], dict):
            config["itsm"] = {"name": None, "capabilities": [], "notes": None}
        config["itsm"]["name"] = os.getenv("AGENT_ITSM_NAME")
    if os.getenv("AGENT_ENV_NAME"):
        config["environment_name"] = os.getenv("AGENT_ENV_NAME")
    return config


# -------------------------------------------------
# Tool detection
# -------------------------------------------------
IAC_TOOLS = [
    "terraform", "tofu", "opentofu", "pulumi", "ansible",
    "kubectl", "helm", "crossplane", "bicep", "cdk",
]

POLICY_TOOLS = [
    "checkov", "tfsec", "trivy", "kics", "terrascan",
    "opa", "conftest", "kyverno",
]

OTHER_USEFUL = ["git", "docker", "podman", "gh", "aws", "az", "gcloud"]


def detect_tools(tool_list: List[str]) -> List[str]:
    found = []
    for tool in tool_list:
        if shutil.which(tool):
            found.append(tool)
    return found


def detect_runtime_context() -> Dict[str, Any]:
    """Gather basic facts about the current runtime."""
    return {
        "os": platform.system(),
        "os_release": platform.release(),
        "python": sys.version.split()[0],
        "architecture": platform.machine(),
        "in_docker": Path("/.dockerenv").exists(),
        "ci": bool(os.getenv("CI") or os.getenv("GITHUB_ACTIONS") or os.getenv("GITLAB_CI")),
        "user": os.getenv("USER") or os.getenv("USERNAME") or "unknown",
        "cwd": str(Path.cwd()),
    }


# -------------------------------------------------
# Manifest builder
# -------------------------------------------------
def build_manifest(config: Optional[Dict[str, Any]] = None) -> str:
    """Build a realistic Environment Manifest based on actual detection + optional config."""
    if config is None:
        config = load_optional_config()

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    runtime = detect_runtime_context()

    # Detect tools
    detected_iac = detect_tools(IAC_TOOLS)
    detected_policy = detect_tools(POLICY_TOOLS)
    detected_other = detect_tools(OTHER_USEFUL)

    # Merge with any user-declared tools
    all_iac = sorted(set(detected_iac + (config.get("known_iac_tools") or [])))
    all_policy = sorted(set(detected_policy + (config.get("known_policy_engines") or [])))

    # ITSM
    itsm = config.get("itsm") or {}
    itsm_name = itsm.get("name") or "not detected"
    itsm_caps = itsm.get("capabilities") or []
    itsm_notes = itsm.get("notes") or (
        "No live ITSM connection configured. "
        "Set AGENT_ITSM_NAME or add itsm section in agent_config.yaml to declare one."
    )

    # Status
    status = "complete" if (all_iac or itsm_name != "not detected") else "partial"
    if runtime["in_docker"] or runtime["ci"]:
        status = "limited"
    if config.get("_config_valid") is False:
        status = "partial"

    # Recommended mode
    recommended = config.get("recommended_operating_mode")
    if not recommended:
        if all_iac or all_policy:
            recommended = "plan-only for IaC + full support with confirmation"
        else:
            recommended = "full support with confirmation (no live IaC tools detected)"

    # Limitations
    limitations = []
    if config.get("_config_error"):
        limitations.append(f"Config validation/load error (see discovery_notes)")
    if itsm_name == "not detected":
        limitations.append("No ITSM / ticketing system configured")
    if not all_iac:
        limitations.append("No Infrastructure-as-Code tools detected on PATH")
    if not all_policy:
        limitations.append("No policy engines / scanners detected on PATH")
    if runtime["in_docker"]:
        limitations.append("Running inside Docker – some host tools may be invisible")
    if runtime["ci"]:
        limitations.append("Running in CI environment")
    limitations.append("Prototype v0.1 – real tool execution not yet enabled")

    # Knowledge sources
    knowledge = [
        "embedded domain knowledge (Horizon, Wildix, EvolveIP, LG, telecoms & connectivity)"
    ] + (config.get("knowledge_sources") or [])

    # Build YAML manually for clean output
    lines = [
        "```yaml",
        "# Environment Manifest",
        f"generated: {now}",
        f"status: {status}",
        f"environment_name: {config.get('environment_name') or 'default'}",
        "",
        "runtime:",
        f"  os: {runtime['os']} {runtime['os_release']}",
        f"  python: {runtime['python']}",
        f"  architecture: {runtime['architecture']}",
        f"  in_docker: {str(runtime['in_docker']).lower()}",
        f"  ci: {str(runtime['ci']).lower()}",
        f"  user: {runtime['user']}",
        f"  cwd: {runtime['cwd']}",
        "",
        "systems:",
        "  itsm:",
        f"    name: \"{itsm_name}\"",
        f"    capabilities: {itsm_caps}",
        f"    notes: \"{itsm_notes}\"",
        "  knowledge:",
        f"    sources: {knowledge}",
        "    notes: \"Static + any user-declared sources\"",
        "  communication:",
        "    channels: [\"CLI chat\"]",
        f"  other_tools: {detected_other}",
        "",
        "infrastructure_as_code:",
        f"  tools_detected: {all_iac}",
        "  state_backends: []",
        "  gitops_controllers: []",
        "  notes: |",
        "    Any apply, destroy, import, or mutating IaC operation is classified as Senior + high-risk.",
        "    Default mode is plan / dry-run / diff only.",
        "    Execution requires both sandbox EXECUTE confirmation and HITM OK.",
        "",
        "policy_engines:",
        f"  static_scanners: {[t for t in all_policy if t in ['checkov', 'tfsec', 'trivy', 'kics', 'terrascan']]}",
        f"  plan_time: {[t for t in all_policy if t in ['opa', 'conftest', 'sentinel']]}",
        f"  admission_runtime: {[t for t in all_policy if t in ['opa', 'kyverno']]}",
        "  notes: |",
        "    Policy evaluation is mandatory before any IaC mutate operation.",
        "    Violations block progression unless explicitly overridden by HITM.",
        "",
        "limitations:",
    ]

    for lim in limitations:
        lines.append(f"  - {lim}")

    config_source = config.get("_config_source", "defaults")
    config_valid = config.get("_config_valid", True)
    config_error = config.get("_config_error")

    lines += [
        "",
        "safety_mode: sandbox",
        f"recommended_operating_mode: \"{recommended}\"",
        "",
        "discovery_notes: |",
        f"  Config source: {config_source}",
        f"  Config schema valid: {str(config_valid).lower()}",
    ]

    if config_error:
        # Indent multi-line error for YAML block scalar
        for err_line in str(config_error).splitlines():
            lines.append(f"  {err_line}")

    lines += [
        "  This Manifest combines live tool detection with optional user configuration.",
        "  Place an agent_config.yaml in the working directory to declare ITSM name,",
        "  known tools, environment name, etc. The file is validated against a schema.",
        "  Safety gates (Sandbox EXECUTE + HITM OK) remain fully active.",
        "```",
    ]

    return "\n".join(lines)
