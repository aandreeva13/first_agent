from __future__ import annotations

import os
from pathlib import Path

from support_bot.context_builder import ContextBuilder
from support_bot.critic import Critic
from support_bot.embeddings import EmbeddingsClient, load_embedding_config
from support_bot.executor import Executor
from support_bot.llm_client import LLMClient, load_llm_config
from support_bot.memory_manager import MemoryManager
from support_bot.planner import Planner
from support_bot.reporter import Reporter
from support_bot.run_manager import RunManager
from support_bot.safety_guard import SafetyGuard
from support_bot.vector_store import ProductVectorStore


def build_support_bot() -> RunManager:
    """Composition root for the refactored Support Bot."""

    memory = MemoryManager(persist_path=Path(".support_bot_memory.json"))
    memory.load()

    # LLM wiring (OpenAI-compatible)
    llm = LLMClient(load_llm_config())

    # Embeddings + Vector store (RAG)
    embeddings = EmbeddingsClient(load_embedding_config())
    vector_store = ProductVectorStore(embeddings=embeddings)

    debug = os.getenv("SUPPORT_BOT_DEBUG") == "1"

    return RunManager(
        planner=Planner(llm=llm),
        context_builder=ContextBuilder(vector_store=vector_store),
        executor=Executor(),
        reporter=Reporter(llm=llm),
        critic=Critic(),
        safety_guard=SafetyGuard(),
        memory_manager=memory,
        debug=debug,
    )
