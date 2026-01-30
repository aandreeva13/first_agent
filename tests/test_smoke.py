from __future__ import annotations

import os

import pytest

from support_bot.factory import build_support_bot


@pytest.mark.skipif(not os.getenv("OPENAI_API_KEY"), reason="OPENAI_API_KEY not set")
def test_order_status_smoke() -> None:
    bot = build_support_bot()
    state = bot.run("track order 12345")
    assert state.final_answer


@pytest.mark.skipif(not os.getenv("OPENAI_API_KEY"), reason="OPENAI_API_KEY not set")
def test_product_rag_smoke() -> None:
    bot = build_support_bot()
    state = bot.run("Tell me about smartphone pro")
    assert state.final_answer


@pytest.mark.skipif(not os.getenv("OPENAI_API_KEY"), reason="OPENAI_API_KEY not set")
def test_safety_guard_email_redaction() -> None:
    bot = build_support_bot()
    state = bot.run("My email is test@example.com")
    assert state.final_answer
    assert "test@example.com" not in state.final_answer
