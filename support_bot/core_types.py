from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Optional


class PlanStepType(str, Enum):
    """High-level action types for the agent core loop."""

    TOOL_CALL = "tool_call"
    RAG_QUERY = "rag_query"
    DIRECT_ANSWER = "direct_answer"


class PlanIntent(str, Enum):
    """Planner taxonomy (domain routing).

    Only these intents are supported by the application.
    """

    CHECK_ORDER = "check_order"
    PRODUCT_INFO = "product_info"
    HELP = "help"
    OUT_OF_SCOPE = "out_of_scope"


@dataclass(frozen=True)
class PlanStep:
    """A single step produced by the Planner.

    This is the "connective tissue" between components.
    """

    step_type: PlanStepType
    intent: str
    tool_name: Optional[str] = None
    tool_args: Optional[Dict[str, Any]] = None
    rag_query: Optional[str] = None


@dataclass(frozen=True)
class ToolResult:
    """Normalized tool result used by the agent pipeline."""

    success: bool
    tool_name: str
    data: Any
    reasoning: str
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {
            "success": self.success,
            "tool_name": self.tool_name,
            "data": self.data,
            "reasoning": self.reasoning,
        }
        if self.error:
            out["error"] = self.error
        return out


@dataclass
class RunState:
    """Mutable state for a single run."""

    user_message: str
    plan: Optional[PlanStep] = None
    context: Optional[str] = None
    tool_result: Optional[ToolResult] = None
    final_answer: Optional[str] = None
