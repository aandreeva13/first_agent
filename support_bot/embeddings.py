from __future__ import annotations

import os
from dataclasses import dataclass
from typing import List, Optional


@dataclass(frozen=True)
class EmbeddingConfig:
    api_key: str
    base_url: Optional[str]
    model: str


def load_embedding_config() -> EmbeddingConfig:
    """Load embedding config from environment.

    Env vars:
    - OPENAI_API_KEY (required)
    - OPENAI_BASE_URL (optional)
    - EMBEDDING_MODEL (preferred) else falls back to text-embedding-3-small
    """

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    base_url = os.getenv("OPENAI_BASE_URL", "").strip() or None
    model = os.getenv("EMBEDDING_MODEL", "").strip() or "text-embedding-3-small"

    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")

    return EmbeddingConfig(api_key=api_key, base_url=base_url, model=model)


class EmbeddingsClient:
    """Minimal OpenAI-compatible embeddings wrapper."""

    def __init__(self, config: EmbeddingConfig):
        self._config = config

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
            print(f"[embeddings] {msg}")

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []

        # The OpenAI embeddings endpoint expects a list of strings.
        self._log(f"embed.request model={self._config.model!r} n={len(texts)}")
        resp = self._client.embeddings.create(model=self._config.model, input=texts)
        vectors = [d.embedding for d in resp.data]
        self._log(f"embed.response vectors={len(vectors)} dim={len(vectors[0]) if vectors else 0}")
        return vectors
