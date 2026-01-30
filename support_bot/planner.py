from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Optional

from support_bot.core_types import PlanIntent, PlanStep, PlanStepType
from support_bot.llm_client import LLMClient


_ORDER_ID_RE = re.compile(r"#?(\d{5})")


_PLANNER_SYSTEM = """You are the Planner component in a customer support bot.

You MUST be strict about domain.

Supported topics (ONLY):
1) Product catalog questions (availability, price, warranty, specs) -> intent: PRODUCT_INFO
2) Store policies / how to use the app (shipping, returns, how to track orders, how to browse products) -> intent: HELP
3) Order tracking by 5-digit order id -> intent: CHECK_ORDER

Everything else MUST be classified as OUT_OF_SCOPE.
Examples of OUT_OF_SCOPE: weather, jokes, coding, politics, general knowledge, personal advice.

Rules:
- Do NOT answer the user. You only output routing JSON.
- If unsure, choose OUT_OF_SCOPE.
- If the user asks for order status, only accept a 5-digit order id. If missing, still route to CHECK_ORDER but set rag_query to ask for the order id.
- For PRODUCT_INFO, use RAG_QUERY and set rag_query to a concise product search query.
- For HELP, use DIRECT_ANSWER.
- For OUT_OF_SCOPE, use DIRECT_ANSWER.

Return ONLY valid JSON with this schema:
{
  "step_type": "TOOL_CALL" | "RAG_QUERY" | "DIRECT_ANSWER",
  "intent": "CHECK_ORDER" | "PRODUCT_INFO" | "HELP" | "OUT_OF_SCOPE",
  "tool_name": "getOrderStatus" | null,
  "tool_args": {"order_id": "12345"} | null,
  "rag_query": string | null
}
"""


@dataclass
class Planner:
    """Planner: LLM-routed planner with deterministic fallback.

    If `llm` is None or fails, falls back to the previous rule-based routing.
    """

    llm: Optional[LLMClient] = None

    def plan(self, user_message: str) -> PlanStep:
        msg = (user_message or "").strip()
        if not msg:
            return PlanStep(step_type=PlanStepType.DIRECT_ANSWER, intent=str(PlanIntent.HELP.value))

        # 1) Try LLM route
        if self.llm is not None:
            try:
                raw = self.llm.chat(system=_PLANNER_SYSTEM, user=msg, temperature=0.0)
                data = json.loads(raw)

                step_type_raw = str(data.get("step_type", "")).strip().upper()
                intent_raw = str(data.get("intent", "")).strip().upper()

                # Validate intent against taxonomy
                intent = intent_raw if intent_raw in {"CHECK_ORDER", "PRODUCT_INFO", "HELP", "OUT_OF_SCOPE"} else "OUT_OF_SCOPE"

                if step_type_raw == "TOOL_CALL":
                    tool_name = data.get("tool_name")
                    tool_args = data.get("tool_args") or {}
                    if tool_name == "getOrderStatus" and isinstance(tool_args, dict):
                        order_id = str(tool_args.get("order_id", "")).lstrip("#")
                        if _ORDER_ID_RE.fullmatch(order_id):
                            return PlanStep(
                                step_type=PlanStepType.TOOL_CALL,
                                intent=intent,
                                tool_name="getOrderStatus",
                                tool_args={"order_id": order_id},
                            )

                if step_type_raw == "RAG_QUERY":
                    rag_query = str(data.get("rag_query") or msg).strip()
                    return PlanStep(
                        step_type=PlanStepType.RAG_QUERY,
                        intent=intent,
                        rag_query=rag_query,
                    )

                if step_type_raw == "DIRECT_ANSWER":
                    return PlanStep(step_type=PlanStepType.DIRECT_ANSWER, intent=intent)

            except Exception:
                # Fall through to deterministic fallback.
                pass

        # 2) Deterministic fallback (strict domain)
        lower = msg.lower()

        # CHECK_ORDER (only if clearly about tracking and has a 5-digit id)
        if any(k in lower for k in ["track", "tracking", "status", "delivery", "shipping", "where is", "order"]):
            order_id_match = _ORDER_ID_RE.search(msg)
            if order_id_match:
                return PlanStep(
                    step_type=PlanStepType.TOOL_CALL,
                    intent="CHECK_ORDER",
                    tool_name="getOrderStatus",
                    tool_args={"order_id": order_id_match.group(1)},
                )
            # Missing id -> still CHECK_ORDER but handled as DIRECT_ANSWER by Reporter refusal/help text.
            return PlanStep(step_type=PlanStepType.DIRECT_ANSWER, intent="CHECK_ORDER")

        # HELP (policies + app usage)
        if any(k in lower for k in ["shipping", "returns", "return", "refund", "exchange", "help", "how do i", "how to", "use the app"]):
            return PlanStep(step_type=PlanStepType.DIRECT_ANSWER, intent="HELP")

        # PRODUCT_INFO -> RAG
        if any(k in lower for k in ["price", "cost", "warranty", "available", "availability", "stock", "spec", "specs", "catalog", "product", "brand", "category"]):
            return PlanStep(step_type=PlanStepType.RAG_QUERY, intent="PRODUCT_INFO", rag_query=msg)

        # Everything else
        return PlanStep(step_type=PlanStepType.DIRECT_ANSWER, intent="OUT_OF_SCOPE")
