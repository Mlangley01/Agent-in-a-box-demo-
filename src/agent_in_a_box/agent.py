"""
Core agent logic for Agent in a Box prototype.

Phase A: the agent is a *client* of the Execution Gateway.
All tool runs go through gateway.execute() — never tool.run() directly.
"""

from __future__ import annotations

import hashlib
import os
import re
import shlex
import uuid
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt

from .prompt import SYSTEM_PROMPT
from .discovery import build_manifest, load_optional_config
from .contracts.execution import (
    ExecutionStatus,
    ToolExecutionRequest,
    ToolExecutionResult,
)
from .contracts.risk import RiskClass
from .control_plane.gateway import ExecutionGateway, build_default_gateway

load_dotenv()

console = Console()


class AgentInABox:
    def __init__(self, gateway: Optional[ExecutionGateway] = None):
        self.messages: List[Dict[str, str]] = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
        self.manifest_acknowledged = False
        self.manifest_text: str = ""
        self.manifest_hash: str = "mf-none"
        self.provider = self._detect_provider()
        self.client = self._init_client()
        self.config = load_optional_config()
        # Single Gateway instance for this session
        self.gateway = gateway or build_default_gateway()
        # Last result that needs approval (sandbox / HITM)
        self._pending: Optional[ToolExecutionRequest] = None

    def _detect_provider(self) -> str:
        if os.getenv("ANTHROPIC_API_KEY"):
            return "anthropic"
        if os.getenv("OPENAI_API_KEY"):
            return "openai"
        return "none"

    def _init_client(self):
        if self.provider == "anthropic":
            from anthropic import Anthropic

            return Anthropic()
        if self.provider == "openai":
            from openai import OpenAI

            return OpenAI()
        return None

    # ------------------------------------------------------------------
    # Gateway client API
    # ------------------------------------------------------------------

    def execute_tool(
        self,
        tool_name: str,
        arguments: Optional[Dict[str, Any]] = None,
        *,
        risk_level: Optional[RiskClass] = None,
        approval_token: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> ToolExecutionResult:
        """
        Sole way the agent runs a tool. Always via Execution Gateway.
        """
        if not self.manifest_acknowledged:
            return ToolExecutionResult(
                status=ExecutionStatus.DENIED,
                message="Manifest not acknowledged — refuse tool execution",
            )

        request = ToolExecutionRequest(
            request_id=f"req-{uuid.uuid4().hex[:10]}",
            idempotency_key=idempotency_key or f"idem-{uuid.uuid4().hex[:12]}",
            manifest_hash=self.manifest_hash,
            tool_name=tool_name,
            arguments=arguments or {},
            risk_level=risk_level,
            requester="agent-cli",
            approval_token=approval_token,
        )
        result = self.gateway.execute(request)

        if result.status == ExecutionStatus.NEEDS_APPROVAL:
            self._pending = request
        else:
            self._pending = None

        return result

    def _format_tool_result(self, result: ToolExecutionResult) -> str:
        lines = [
            f"**Status:** `{result.status.value}`",
            f"**Audit ID:** `{result.audit_id or 'n/a'}`",
            f"**Duration:** {result.duration_ms} ms",
        ]
        if result.message:
            lines.append(f"**Message:** {result.message}")
        if result.stdout:
            lines.append(f"**Stdout:**\n```\n{result.stdout}\n```")
        if result.stderr:
            lines.append(f"**Stderr:**\n```\n{result.stderr}\n```")
        if result.status == ExecutionStatus.NEEDS_APPROVAL:
            lines.append(
                "\n→ Reply **EXECUTE** (sandbox) or **OK** (HITM) to approve the pending tool, "
                "or **REJECT** to cancel."
            )
        return "\n".join(lines)


    def _try_parse_playbook_command(self, user_input: str) -> Optional[str]:
        """
          /playbooks
          /playbook horizon-reg
          /playbook triage-horizon-reg
        """
        raw = user_input.strip()
        low = raw.lower()
        if low in ("/playbooks", "playbooks"):
            try:
                from .playbooks.runner import list_playbooks
            except ModuleNotFoundError:
                return (
                    "**Playbooks package not installed.** "
                    "Copy `src/agent_in_a_box/playbooks/` then restart."
                )
            return (
                "**Available playbooks:**\n"
                + "\n".join(f"- `{p}`" for p in list_playbooks())
                + "\n\nRun: `/playbook horizon-reg`"
            )

        if not low.startswith("/playbook"):
            return None

        parts = raw.split(None, 1)
        if len(parts) < 2:
            return "Usage: `/playbook horizon-reg`"

        try:
            from .playbooks.runner import run_playbook
        except ModuleNotFoundError:
            return (
                "**Playbooks package not installed.**\n\n"
                "Copy the `src/agent_in_a_box/playbooks/` folder into your project "
                "(or re-extract the latest Phase A zip), then restart."
            )

        def _exec(tool_name, arguments, risk_level=None, approval_token=None):
            return self.execute_tool(
                tool_name,
                arguments,
                risk_level=risk_level,
                approval_token=approval_token,
            )

        return run_playbook(parts[1].strip(), _exec)

    def _try_parse_tool_command(self, user_input: str) -> Optional[str]:
        """
        Demo / operator commands (no LLM required):

          /tools
          /tool echo text=hello
          /tool system_info
          /tool echo text=hi risk=mutate
        """
        raw = user_input.strip()
        if raw.lower() in ("/tools", "tools"):
            names = self.gateway.registry.list_tools()
            return "**Registered tools (via Gateway only):**\n" + "\n".join(
                f"- `{n}`" for n in names
            )

        if not raw.lower().startswith("/tool"):
            return None

        # /tool name key=value key=value
        try:
            parts = shlex.split(raw)
        except ValueError as e:
            return f"Could not parse command: {e}"

        if len(parts) < 2:
            return "Usage: `/tool <name> [key=value ...]`  e.g. `/tool echo text=hello`"

        tool_name = parts[1]
        arguments: Dict[str, Any] = {}
        risk_level: Optional[RiskClass] = None

        for token in parts[2:]:
            if token.startswith("risk="):
                val = token.split("=", 1)[1].lower()
                try:
                    risk_level = RiskClass(val)
                except ValueError:
                    return f"Unknown risk class: {val} (use read|plan|mutate|senior)"
            elif "=" in token:
                k, v = token.split("=", 1)
                arguments[k] = v
            else:
                # bare token → text= for echo convenience
                arguments.setdefault("text", token)

        result = self.execute_tool(tool_name, arguments, risk_level=risk_level)
        return self._format_tool_result(result)

    def _handle_approval(self, user_input: str) -> Optional[str]:
        token = user_input.strip().upper()
        if token not in ("EXECUTE", "OK", "REJECT"):
            return None

        if self._pending is None:
            return "No pending tool approval."

        if token == "REJECT":
            self._pending = None
            return "Pending tool execution **rejected**."

        # Re-submit with approval token (new request_id, same idempotency would replay deny —
        # use new idempotency key for the approved attempt)
        pending = self._pending
        result = self.execute_tool(
            pending.tool_name,
            pending.arguments,
            risk_level=pending.risk_level,
            approval_token=token,
            idempotency_key=f"idem-approved-{uuid.uuid4().hex[:10]}",
        )
        return self._format_tool_result(result)

    # ------------------------------------------------------------------
    # LLM
    # ------------------------------------------------------------------

    def _call_llm(self, user_input: str) -> str:
        self.messages.append({"role": "user", "content": user_input})

        if self.provider == "none":
            return (
                "[DEMO MODE – No API key detected]\n\n"
                "LLM replies are simulated. **Tools still work** via the Execution Gateway:\n\n"
                "- `/tools` — list registered tools\n"
                "- `/tool echo text=hello` — run echo (read)\n"
                "- `/playbook horizon-reg` — Horizon registration triage playbook\n"
                "- `/tool echo text=hi risk=mutate` — needs **EXECUTE** approval\n\n"
                "Set OPENAI_API_KEY or ANTHROPIC_API_KEY for real conversational support."
            )

        try:
            if self.provider == "openai":
                response = self.client.chat.completions.create(
                    model=os.getenv("LLM_MODEL", "gpt-4o"),
                    messages=self.messages,
                    temperature=0.3,
                )
                content = response.choices[0].message.content
            else:
                system = self.messages[0]["content"]
                msgs = [m for m in self.messages if m["role"] != "system"]
                response = self.client.messages.create(
                    model=os.getenv("LLM_MODEL", "claude-3-5-sonnet-20241022"),
                    max_tokens=4096,
                    system=system,
                    messages=msgs,
                    temperature=0.3,
                )
                content = response.content[0].text

            self.messages.append({"role": "assistant", "content": content})
            return content

        except Exception as e:
            return f"[Error calling LLM]: {e}"

    def generate_manifest(self) -> str:
        return build_manifest(self.config)

    def start(self):
        console.print(
            Panel.fit(
                "[bold blue]Agent in a Box[/bold blue]\n"
                "Prototype – 1st & 2nd Line Support Orchestrator\n"
                f"Provider: {self.provider.upper() if self.provider != 'none' else 'DEMO (no API key)'}\n"
                f"Gateway: active · tools: {', '.join(self.gateway.registry.list_tools())}",
                border_style="blue",
            )
        )

        console.print(
            "\n[bold yellow]→ Running Discovery Phase (live detection + optional config)...[/bold yellow]\n"
        )

        manifest = self.generate_manifest()
        self.manifest_text = manifest
        self.manifest_hash = "mf-" + hashlib.sha256(manifest.encode("utf-8")).hexdigest()[:16]

        console.print(Markdown(manifest))
        console.print(f"\n[dim]manifest_hash: {self.manifest_hash}[/dim]\n")

        self.messages.append(
            {
                "role": "user",
                "content": (
                    "Here is the Environment Manifest generated by the local discovery engine. "
                    "Treat this as authoritative for the current session:\n\n" + manifest
                ),
            }
        )
        self.messages.append(
            {
                "role": "assistant",
                "content": "Environment Manifest received and locked for this session. Awaiting acknowledgement.",
            }
        )

        console.print(
            "\n[bold]Please review the Environment Manifest above.[/bold]\n"
            "Type [green]ACK[/green] (or [green]yes[/green]) to acknowledge and enter support mode.\n"
        )

        while True:
            ack = Prompt.ask("Acknowledge Manifest").strip().lower()
            if ack in ("ack", "yes", "y", "ok", "acknowledge"):
                self.manifest_acknowledged = True
                console.print(
                    "\n[green]✓ Manifest acknowledged. Entering support mode.[/green]\n"
                )
                break
            console.print("[red]Please type ACK or yes to continue.[/red]")

        console.print(
            "[dim]Type your support query, tool, or playbook command.[/dim]\n"
            "[dim]  /tools | /tool echo text=hello | /playbook horizon-reg[/dim]\n"
            "[dim]Safety gates: EXECUTE (sandbox) · OK (HITM) · REJECT[/dim]\n"
            "[dim]exit to leave[/dim]\n"
        )

        while True:
            try:
                user_input = Prompt.ask("[bold cyan]You[/bold cyan]")
            except (KeyboardInterrupt, EOFError):
                console.print("\n[yellow]Exiting...[/yellow]")
                break

            text = user_input.strip()
            if not text:
                continue
            if text.lower() in ("exit", "quit", "q"):
                console.print("[yellow]Goodbye.[/yellow]")
                break

            # 1) Approval tokens for pending Gateway needs_approval
            approval_reply = self._handle_approval(text)
            if approval_reply is not None:
                console.print()
                console.print(
                    Panel(Markdown(approval_reply), title="Gateway", border_style="yellow")
                )
                console.print()
                continue

            # 2) Playbooks (checklist + Gateway tools)
            playbook_reply = self._try_parse_playbook_command(text)
            if playbook_reply is not None:
                console.print()
                console.print(
                    Panel(
                        Markdown(playbook_reply),
                        title="Playbook",
                        border_style="magenta",
                    )
                )
                console.print()
                continue

            # 3) Explicit tool commands → Gateway only
            tool_reply = self._try_parse_tool_command(text)
            if tool_reply is not None:
                console.print()
                console.print(
                    Panel(Markdown(tool_reply), title="Gateway", border_style="cyan")
                )
                console.print()
                continue

            # 3) Normal chat / demo LLM
            with console.status("[bold green]Thinking...[/bold green]"):
                reply = self._call_llm(text)

            console.print()
            console.print(Panel(Markdown(reply), title="Agent", border_style="green"))
            console.print()
