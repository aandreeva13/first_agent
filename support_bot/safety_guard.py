from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable, Optional

from support_bot.core_types import PlanStep, PlanStepType


_EMAIL_RE = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.IGNORECASE)


@dataclass
class SafetyGuard:
    """Safety Guard: enforces simple governance checks.

    Lab version:
    - tool allowlist enforcement
    - basic PII redaction (emails)

    Returns `None` if allowed; otherwise returns a user-facing block message.
    """

    allowed_tools: Iterable[str] = field(
        default_factory=lambda: {
            "getOrderStatus",
            "listAllOrders",
            "listAllProducts",
            "searchOrders",
            "searchProducts",
            "checkProductQuantity",
        }
    )

    def check_input(self, user_message: str) -> Optional[str]:
        # Example policy: reject obviously empty/too long messages.
        msg = (user_message or "").strip()
        if not msg:
            return "Please enter a message."
        if len(msg) > 2000:
            return "Your message is too long. Please shorten it."
        return None

    def check_plan(self, plan: PlanStep) -> Optional[str]:
        if plan.step_type == PlanStepType.TOOL_CALL and plan.tool_name:
            if plan.tool_name not in set(self.allowed_tools):
                return f"Tool '{plan.tool_name}' is not allowed."
        return None

    def sanitize_output(self, text: str) -> str:
        # Redact emails in outputs.
        return _EMAIL_RE.sub("[redacted-email]", text or "")
