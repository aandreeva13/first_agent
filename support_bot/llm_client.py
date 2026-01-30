from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv


@dataclass
class LLMConfig:
    api_key: str
    base_url: Optional[str]
    model: str


def load_llm_config() -> LLMConfig:
    """Load LLM config from environment.

    Supported env vars:
    - OPENAI_API_KEY (required)
    - OPENAI_BASE_URL (optional)

    Model:
    - LLM_MODEL (preferred; matches your Velocity naming)
    - OPENAI_MODEL (fallback)

    Notes:
    - The OpenAI SDK expects the *model name* understood by your gateway/provider.
    """

    load_dotenv(override=False)

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    base_url = os.getenv("OPENAI_BASE_URL", "").strip() or None

    model = os.getenv("LLM_MODEL", "").strip() or os.getenv("OPENAI_MODEL", "").strip() or "gpt-4o-mini"

    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")

    return LLMConfig(api_key=api_key, base_url=base_url, model=model)


class LLMClient:
    """Minimal OpenAI-compatible chat client wrapper.

    Logging:
    - set `SUPPORT_BOT_DEBUG=1` to log calls (without leaking secrets)
    """

    def __init__(self, config: LLMConfig):
        self._config = config

        # Lazy import so the rest of the project can run without openai installed.
        try:
            from openai import OpenAI  # type: ignore
        except Exception as e:  # noqa: BLE001
            raise RuntimeError(
                "openai package is not installed. Add it to requirements.txt (e.g., openai==1.x)."
            ) from e

        self._client = OpenAI(api_key=config.api_key, base_url=config.base_url)

    @property
    def model(self) -> str:
        return self._config.model

    def _log(self, msg: str) -> None:
        if os.getenv("SUPPORT_BOT_DEBUG") == "1":
            print(f"[llm] {msg}")

    def chat(self, system: str, user: str, temperature: float = 0.0) -> str:
        # Avoid dumping full prompts (they can be large / contain user data).
        self._log(
            f"chat.request base_url={self._config.base_url!r} model={self._config.model!r} temp={temperature} sys_chars={len(system)} user_chars={len(user)}"
        )

        resp = self._client.chat.completions.create(
            model=self._config.model,
            temperature=temperature,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )

        text = (resp.choices[0].message.content or "").strip()
        self._log(f"chat.response chars={len(text)}")
        return text
