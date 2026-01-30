from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any, Dict, List

from support_bot.core_types import PlanStep, PlanStepType, ToolResult
from support_bot.vector_store import ProductVectorStore


def _excerpt_for_product(p: Dict[str, Any], max_chars: int = 220) -> str:
    text = (p.get("description") or "")
    text = " ".join(str(text).split())
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 1].rstrip() + "…"


@dataclass
class ContextBuilder:
    """ContextBuilder: RAG retriever for product questions.

    Returns a structured ToolResult so the system is deterministic + debuggable.
    """

    vector_store: ProductVectorStore
    top_k: int = int(os.getenv("SUPPORT_BOT_RAG_TOP_K", "6"))

    def build(self, plan: PlanStep) -> ToolResult:
        if plan.step_type != PlanStepType.RAG_QUERY or not plan.rag_query:
            return ToolResult(success=True, tool_name="rag_retrieve", data={"query": "", "matches": []}, reasoning="no rag query")

        t0 = time.perf_counter()
        hits = self.vector_store.query(plan.rag_query, top_k=self.top_k)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        matches: List[Dict[str, Any]] = []
        for h in hits:
            p = h.product
            matches.append(
                {
                    "id": p.get("id"),
                    "name": p.get("name"),
                    "brand": p.get("brand"),
                    "category": p.get("category"),
                    "price": p.get("price"),
                    "stock": p.get("stock"),
                    "warranty": p.get("warranty"),
                    "score": h.score,
                    "excerpt": _excerpt_for_product(p),
                }
            )

        ids = [str(m.get("id")) for m in matches if m.get("id")]
        summary = f"top_k={self.top_k} took_ms={elapsed_ms:.1f} ids={ids}"

        return ToolResult(
            success=True,
            tool_name="rag_retrieve",
            data={"query": plan.rag_query, "matches": matches},
            reasoning=summary,
        )
