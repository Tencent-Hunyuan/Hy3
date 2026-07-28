"""文件摘要记忆层：记录本进程/会话内已读过的文件摘要，避免重复整文件读取。

痛点：Agent 在长任务里常反复 read_file 同一个大文件，每次都把全文塞回上下文，
既费 token 又让关键信息被后续折叠冲掉。本层在 read_file 命中时记录
(mtime, size, 行数, 前若干行片段, def/class 符号)，并提供 recall_file 工具让
Agent 用一次廉价的结构化摘要替代再次整读——这是消除“重复读文件”的直接手段。

存储为进程级单例（default_store），AgentEngine.run 开头会 clear 以保证会话隔离。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class FileSummary:
    path: str
    line_count: int
    size: int
    mtime: float
    snippet: str  # 前若干行拼接（已截断）
    symbols: list[str] = field(default_factory=list)


_SYMBOL_RE = re.compile(r"^\s*(?:def|class)\s+([A-Za-z_]\w*)", re.MULTILINE)
_SNIPPET_LINES = 40


class FileSummaryStore:
    def __init__(self) -> None:
        self._store: dict[str, FileSummary] = {}

    def record(self, path, text: str) -> FileSummary:
        p = Path(path)
        try:
            st = p.stat()
            mtime = st.st_mtime
            size = st.st_size
        except Exception:
            mtime = 0.0
            size = len(text.encode("utf-8", "replace"))
        lines = text.splitlines()
        snippet = "\n".join(lines[:_SNIPPET_LINES])
        if len(lines) > _SNIPPET_LINES:
            snippet += f"\n... (省略剩余 {len(lines) - _SNIPPET_LINES} 行)"
        summary = FileSummary(
            path=str(p.resolve()),
            line_count=len(lines),
            size=size,
            mtime=mtime,
            snippet=snippet,
            symbols=_SYMBOL_RE.findall(text),
        )
        self._store[_key(path)] = summary
        return summary

    def recall(self, path) -> Optional[FileSummary]:
        return self._store.get(_key(path))

    def forget(self, path) -> None:
        self._store.pop(_key(path), None)

    def all(self) -> list[FileSummary]:
        return list(self._store.values())

    def clear(self) -> None:
        self._store.clear()


def _key(path) -> str:
    """归一化 key：绝对化并解析符号链接，保证 record/recall 一致。"""
    return str(Path(path).resolve())


_DEFAULT = FileSummaryStore()


def default_store() -> FileSummaryStore:
    return _DEFAULT


def clear_default() -> None:
    _DEFAULT.clear()
