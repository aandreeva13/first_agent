from __future__ import annotations

import os
from dataclasses import dataclass

from support_bot.context_builder import ContextBuilder
from support_bot.core_types import PlanStepType, RunState
from support_bot.critic import Critic
from support_bot.executor import Executor
from support_bot.memory_manager import MemoryManager
from support_bot.planner import Planner
from support_bot.reporter import Reporter
from support_bot.safety_guard import SafetyGuard


@dataclass
class RunManager:
    """RunManager/Core Loop: orchestrates the archetypes + governance."""

    # Core loop
    planner: Planner
    context_builder: ContextBuilder
    executor: Executor
    reporter: Reporter
    critic: Critic

    # Governance
    safety_guard: SafetyGuard
    memory_manager: MemoryManager

    debug: bool = False

    def _log(self, msg: str) -> None:
        if self.debug or os.getenv("SUPPORT_BOT_DEBUG") == "1":
            print(f"[support-bot] {msg}")

    def run(self, user_message: str) -> RunState:
        state = RunState(user_message=user_message)
        self._log(f"run.start user_message={user_message!r}")

        # 0) Safety Guard (input)
        blocked = self.safety_guard.check_input(user_message)
        if blocked:
            self._log(f"safety_guard.block_input reason={blocked!r}")
            state.final_answer = blocked
            return state

        # 0.5) Memory (ingest user)
        self.memory_manager.add("user", user_message)
        self._log(f"memory.add role='user' size={self.memory_manager.debug()['messages']}")

        # 1) Planner
        state.plan = self.planner.plan(user_message)
        self._log(f"planner.plan step_type={state.plan.step_type} tool={state.plan.tool_name!r} intent={state.plan.intent!r}")

        # 1.25) Hard gate: OUT_OF_SCOPE must bypass context/tools and return canned refusal
        if str(getattr(state.plan, "intent", "") or "").strip().upper() == "OUT_OF_SCOPE":
            state.final_answer = (
                "I can’t help with that. I can only help with:\n"
                "- Product info (price, stock, warranty, specs)\n"
                "- Store policies (shipping/returns)\n"
                "- Order tracking (with a 5-digit order ID)\n\n"
                "Examples you can ask:\n"
                "- ‘track order 12345’\n"
                "- ‘show me products’\n"
                "- ‘what’s the warranty for the Wireless Earbuds Pro?’"
            )
            self._log("hard_gate.out_of_scope")
            state.final_answer = self.safety_guard.sanitize_output(state.final_answer)
            self.memory_manager.add("assistant", state.final_answer)
            self.memory_manager.save()
            return state

        # 1.5) Safety Guard (plan/tool allowlist)
        blocked = self.safety_guard.check_plan(state.plan)
        if blocked:
            self._log(f"safety_guard.block_plan reason={blocked!r}")
            state.final_answer = blocked
            self.memory_manager.add("assistant", state.final_answer)
            self.memory_manager.save()
            return state

        # 2) Context Builder (RAG retriever)
        if state.plan.step_type == PlanStepType.RAG_QUERY:
            memory_context = self.memory_manager.export_compact_context(limit=6)
            state.tool_result = self.context_builder.build(state.plan)
            state.context = memory_context
            self._log(
                f"context_builder.done tool={state.tool_result.tool_name!r} success={state.tool_result.success}"
            )

        # 3) Executor (only for tools)
        if state.plan.step_type == PlanStepType.TOOL_CALL:
            state.tool_result = self.executor.execute(state.plan)
            self._log(
                f"executor.done tool={state.tool_result.tool_name!r} success={state.tool_result.success}"
            )

        # 4) Reporter (draft)
        state.final_answer = self.reporter.format(
            user_message=user_message,
            plan=state.plan,
            context=state.context or "",
            tool_result=state.tool_result,
        )
        self._log(f"reporter.done chars={len(state.final_answer or '')}")

        # 5) Critic (final pass)
        state.final_answer = self.critic.review(state)
        self._log(f"critic.done chars={len(state.final_answer or '')}")

        # 6) Safety Guard (output sanitation)
        state.final_answer = self.safety_guard.sanitize_output(state.final_answer or "")
        self._log("safety_guard.sanitize_output done")

        # 7) Memory (persist assistant)
        self.memory_manager.add("assistant", state.final_answer)
        self.memory_manager.save()
        self._log(f"memory.add role='assistant' size={self.memory_manager.debug()['messages']}")

        self._log("run.end")
        return state
