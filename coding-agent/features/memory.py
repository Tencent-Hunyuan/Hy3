"""2 层记忆：
- 短期：当前会话内的滚动摘要（recent turns）
- 长期：跨会话、按主题保存的笔记（关键词召回，无向量依赖）
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from pydantic import BaseModel, Field


LONG_TERM_DIR = Path.home() / ".coding-agent" / "memory"


class Note(BaseModel):
    id: str
    topic: str
    content: str
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    tags: List[str] = Field(default_factory=list)


class MemorySystem:
    def __init__(
        self,
        workspace: str | Path,
        max_short: int = 12,
        long_dir: Optional[Path] = None,
    ) -> None:
        self.workspace = Path(workspace).resolve()
        self.max_short = max_short
        self._short: list[dict] = []
        self.long_dir = Path(long_dir) if long_dir else LONG_TERM_DIR

    # ---- 短期记忆 ----
    def push_short(self, role: str, content: str) -> None:
        self._short.append({"role": role, "content": content})
        if len(self._short) > self.max_short:
            self._short = self._short[-self.max_short :]

    def short_context(self) -> str:
        return "\n".join(f"{m['role']}: {m['content']}" for m in self._short)

    def clear_short(self) -> None:
        self._short = []

    # ---- 长期记忆 ----
    def save_note(
        self, topic: str, content: str, tags: Optional[list[str]] = None
    ) -> Note:
        self.long_dir.mkdir(parents=True, exist_ok=True)
        note_id = (
            datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
            + "-"
            + str(abs(hash(topic)) % 1000)
        )
        note = Note(id=note_id, topic=topic, content=content, tags=tags or [])
        (self.long_dir / f"{note.id}.json").write_text(
            note.model_dump_json(indent=2), encoding="utf-8"
        )
        return note

    def recall(self, query: str, k: int = 3) -> List[Note]:
        q = set(re.findall(r"\w+", query.lower()))
        scored: list[tuple[int, Note]] = []
        if self.long_dir.exists():
            for p in self.long_dir.glob("*.json"):
                try:
                    n = Note.model_validate_json(p.read_text(encoding="utf-8"))
                except Exception:
                    continue
                text = (n.topic + " " + n.content + " " + " ".join(n.tags)).lower()
                keys = set(re.findall(r"\w+", text))
                score = len(q & keys)
                if score > 0:
                    scored.append((score, n))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [n for _, n in scored[:k]]

    def all_notes(self) -> List[Note]:
        if not self.long_dir.exists():
            return []
        out: list[Note] = []
        for p in self.long_dir.glob("*.json"):
            try:
                out.append(Note.model_validate_json(p.read_text(encoding="utf-8")))
            except Exception:
                continue
        return out
