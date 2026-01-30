from __future__ import annotations

from dataclasses import dataclass

from support_bot.core_types import PlanStepType, RunState


@dataclass
class Critic:
    """Critic: reviews the draft answer and run state.

    Lab intent:
    - deterministic, explainable checks
    - no re-planning / no extra tool calls (keeps the loop simple)

    In a more advanced version, the Critic could propose a revised `PlanStep`.
    """

    def review(self, state: RunState) -> str:
        """Return an adjusted final answer (or the original if OK)."""

        draft = state.final_answer or ""

        # If tool execution failed, ensure we surface a clear error to user.
        if state.plan and state.plan.step_type == PlanStepType.TOOL_CALL:
            if state.tool_result and not state.tool_result.success:
                return state.tool_result.error or "The requested action failed."

            # Sanity check for getOrderStatus response shape.
            if state.tool_result and state.tool_result.tool_name == "getOrderStatus":
                data = state.tool_result.data
                if isinstance(data, dict):
                    missing = [k for k in ["order_id", "status"] if k not in data]
                    if missing:
                        return (
                            "I retrieved order data but it looks incomplete. "
                            f"Missing fields: {', '.join(missing)}."
                        )

        # If RAG path had no context, steer the user.
        if state.plan and state.plan.step_type == PlanStepType.RAG_QUERY:
            if not (state.context or "").strip() or state.context == "No relevant products found in catalog.":
                return (
                    "I couldn't find anything relevant in our catalog. "
                    "Try searching with a product name, brand, or category."
                )

        # Basic quality guard: avoid returning an empty message.
        if not draft.strip():
            return "I couldn't generate a response for that request."

        return draft
