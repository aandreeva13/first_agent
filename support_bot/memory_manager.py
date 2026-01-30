from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Literal, Optional

Role = Literal["user", "assistant"]


@dataclass
class MemoryMessage:
    role: Role
    content: str


@dataclass
class MemoryManager:
    """Memory Manager: stores conversation state.

    Lab design:
    - per-process in-memory history
    - optional JSON persistence for demos
    """

    persist_path: Optional[Path] = None
    _messages: List[MemoryMessage] = field(default_factory=list)

    def add(self, role: Role, content: str) -> None:
        self._messages.append(MemoryMessage(role=role, content=content))

    def recent(self, limit: int = 10) -> List[MemoryMessage]:
        return self._messages[-limit:]

    def export_compact_context(self, limit: int = 6) -> str:
        """Return a short, deterministic context string."""

        msgs = self.recent(limit=limit)
        if not msgs:
            return ""
        lines: List[str] = ["Conversation (most recent first):"]
        for m in reversed(msgs):
            lines.append(f"- {m.role}: {m.content}")
        return "\n".join(lines)

    def save(self) -> None:
        if not self.persist_path:
            return
        payload = [{"role": m.role, "content": m.content} for m in self._messages]
        self.persist_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def load(self) -> None:
        if not self.persist_path:
            return
        try:
            raw = self.persist_path.read_text(encoding="utf-8")
            data = json.loads(raw)
            if isinstance(data, list):
                self._messages = [
                    MemoryMessage(role=d["role"], content=d["content"])
                    for d in data
                    if isinstance(d, dict) and d.get("role") in {"user", "assistant"} and isinstance(d.get("content"), str)
                ]
        except FileNotFoundError:
            return
        except json.JSONDecodeError:
            return

    def debug(self) -> Dict[str, int]:
        return {"messages": len(self._messages)}
