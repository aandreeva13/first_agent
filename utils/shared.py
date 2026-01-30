from dataclasses import dataclass
from typing import Optional, Any

@dataclass
class PlanStep:
    """Carries the Planner's intent."""
    action_type: str  # e.g., 'check_order', 'product_info', 'general_chat'
    parameters: dict  # e.g., {'order_id': '123'} or {'query': 'return policy'}
    reasoning: str    # Why the planner chose this

@dataclass
class ToolResult:
    """Carries the result from the Executor or ContextBuilder."""
    success: bool
    data: Any
    message: str
    