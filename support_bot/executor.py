from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict

from agent_tools import AVAILABLE_TOOLS
from support_bot.core_types import PlanStep, PlanStepType, ToolResult


@dataclass
class Executor:
    """Executor: safely invokes tools.

    In production you'd add:
    - allowlists
    - argument validation
    - rate limiting
    - audit logging

    For the lab we keep it simple and explicit.
    """

    tool_registry: Dict[str, Dict[str, Any]] = field(default_factory=lambda: AVAILABLE_TOOLS)

    def execute(self, plan: PlanStep) -> ToolResult:
        if plan.step_type != PlanStepType.TOOL_CALL or not plan.tool_name:
            return ToolResult(
                success=False,
                tool_name="executor",
                data=None,
                reasoning="Executor received a non-tool plan step.",
                error="Invalid plan step for tool execution",
            )

        tool_name = plan.tool_name
        tool_meta = self.tool_registry.get(tool_name)
        if not tool_meta:
            return ToolResult(
                success=False,
                tool_name=tool_name,
                data=None,
                reasoning=f"Requested tool '{tool_name}' is not in the registry.",
                error=f"Unknown tool: {tool_name}",
            )

        fn: Callable[..., Any] = tool_meta["function"]
        args = plan.tool_args or {}

        try:
            raw = fn(**args)
            # NOTE: existing tools return agent_tools.ToolResult; normalize here.
            return ToolResult(
                success=bool(getattr(raw, "success", False)),
                tool_name=str(getattr(raw, "tool_name", tool_name)),
                data=getattr(raw, "data", None),
                reasoning=str(getattr(raw, "reasoning", "")),
                error=getattr(raw, "error", None),
            )
        except TypeError as e:
            return ToolResult(
                success=False,
                tool_name=tool_name,
                data=None,
                reasoning="Tool invocation failed due to invalid arguments.",
                error=str(e),
            )
        except Exception as e:  # noqa: BLE001 (lab code)
            return ToolResult(
                success=False,
                tool_name=tool_name,
                data=None,
                reasoning="Tool invocation failed due to an unexpected error.",
                error=str(e),
            )
