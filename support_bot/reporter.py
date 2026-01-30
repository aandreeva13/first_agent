from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Optional

from support_bot.core_types import PlanStep, PlanStepType, ToolResult
from support_bot.llm_client import LLMClient


_REPORTER_SYSTEM = """You are the Reporter component in an 'Anatomy of an Agent' customer support bot.

You must:
- Write a concise, helpful, user-facing response.
- Use ONLY the provided structured data (tool_result and/or context).
- Never invent order statuses, tracking numbers, prices, or inventory.

Return ONLY the final answer text (no JSON).
"""


@dataclass
class Reporter:
    """Reporter: formats the final user-facing response.

    If `llm` is provided, it will be used to generate the final text.
    Otherwise it falls back to deterministic formatting.
    """

    llm: Optional[LLMClient] = None

    def format(self, user_message: str, plan: PlanStep, context: str, tool_result: Optional[ToolResult]) -> str:
        intent = str(getattr(plan, "intent", "") or "").strip().upper()

        # OUT_OF_SCOPE: always refuse (never answer normally)
        if intent == "OUT_OF_SCOPE":
            return (
                "I can’t help with that. I can only help with:\n"
                "- Product info (price, stock, warranty, specs)\n"
                "- Store policies (shipping/returns)\n"
                "- Order tracking (with a 5-digit order ID)\n\n"
                "Examples you can ask:\n"
                "- ‘track order 12345’\n"
                "- ‘show me products’\n"
                "- ‘what’s the warranty for the Wireless Earbuds Pro?’"
            )

        # CHECK_ORDER but missing id (planner may route DIRECT_ANSWER)
        if intent == "CHECK_ORDER" and plan.step_type != PlanStepType.TOOL_CALL:
            return "Share your 5-digit order ID (e.g., 12345) and I’ll check the status."

        # 1) LLM formatting (preferred) - only for supported intents
        if self.llm is not None and intent in {"CHECK_ORDER", "PRODUCT_INFO", "HELP"}:
            try:
                payload = {
                    "user_message": user_message,
                    "plan": plan.__dict__,
                    "context": context,
                    "tool_result": tool_result.to_dict() if tool_result else None,
                }
                return self.llm.chat(
                    system=_REPORTER_SYSTEM,
                    user=json.dumps(payload, ensure_ascii=False),
                    temperature=0.2,
                )
            except Exception:
                pass

        # 2) Deterministic formatting (fallback)
        if plan.step_type == PlanStepType.TOOL_CALL:
            if not tool_result:
                return "I couldn't execute the requested action."
            if not tool_result.success:
                return tool_result.error or "The requested action failed."

            if tool_result.tool_name == "getOrderStatus" and isinstance(tool_result.data, dict):
                o = tool_result.data
                items = o.get("items") or []
                items_text = "\n".join([f"- {i.get('product_id')} × {i.get('quantity')}" for i in items])
                return (
                    f"Order #{o.get('order_id')}\n"
                    f"Status: {o.get('status')}\n"
                    f"Order date: {o.get('order_date')}\n"
                    f"Estimated delivery: {o.get('estimated_delivery')}\n"
                    f"Tracking: {o.get('tracking_number') or 'Pending'}\n\n"
                    f"Items:\n{items_text}\n\n"
                    f"Total: ${o.get('total_amount')}"
                )

            return "Request completed successfully."

        # RAG retrieval output (structured tool_result)
        if tool_result and tool_result.tool_name == "rag_retrieve" and isinstance(tool_result.data, dict):
            matches = tool_result.data.get("matches") or []
            if not matches:
                return (
                    "I couldn't find anything relevant in our catalog. "
                    "Try searching with a product name, brand, or a specific feature (e.g., 'smartphone', 'battery', 'OLED')."
                )

            # Format as blocks so the UI can render cards.
            lines = []
            for m in matches:
                lines.extend(
                    [
                        f"{m.get('name')}",
                        f"ID: {m.get('id')}",
                        f"Brand: {m.get('brand')}",
                        f"Category: {m.get('category')}",
                        f"Price: {m.get('price')}",
                        f"In Stock: {m.get('stock')}",
                        f"Warranty: {m.get('warranty')}",
                        "",
                    ]
                )

            return "\n".join(lines).strip()

        if context and context.strip():
            return f"Based on our catalog:\n\n{context}"

        return (
            "I couldn't find anything relevant in our catalog. "
            "Try searching with keywords like a product name, brand, or category."
        )
