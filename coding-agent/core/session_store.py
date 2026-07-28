"""Session 持久化：把对话历史与快照存为 JSON，可恢复。"""
from __future__ import annotations

import json
import re
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SESSION_DIR = Path.home() / ".coding-agent" / "sessions"

# 写入类工具成功时输出的标记（已创建 / 已覆盖 / 已修补），其后可能紧跟全角括号
# 包裹的字符数，如「已创建 /abs/f.txt（2 字符）」，也可能无后缀。路径在「（」前结束。
_WRITE_OK_RE = re.compile(r"(?:已创建|已覆盖|已修补)\s+(\S+?)(?:\s*（[^）]*）)?\s*$")


@dataclass
class Turn:
    role: str
    content: str
    ts: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class Session:
    session_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    updated_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    turns: list[Turn] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    # ---- persistence ----
    def save(self, session_dir: str | Path = SESSION_DIR) -> Path:
        sd = Path(session_dir)
        sd.mkdir(parents=True, exist_ok=True)
        self.updated_at = datetime.now(timezone.utc).isoformat()
        path = sd / f"{self.session_id}.json"
        path.write_text(
            json.dumps(asdict(self), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return path

    @classmethod
    def load(cls, session_id: str, session_dir: str | Path = SESSION_DIR) -> "Session":
        path = Path(session_dir) / f"{session_id}.json"
        if not path.exists():
            raise FileNotFoundError(session_id)
        data = json.loads(path.read_text(encoding="utf-8"))
        data["turns"] = [Turn(**t) for t in data.get("turns", [])]
        return cls(**data)

    @classmethod
    def list_sessions(cls, session_dir: str | Path = SESSION_DIR) -> list[dict]:
        sd = Path(session_dir)
        if not sd.exists():
            return []
        out: list[dict] = []
        for p in sorted(
            sd.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True
        ):
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
                out.append(
                    {
                        "session_id": d.get("session_id"),
                        "updated_at": d.get("updated_at"),
                        "turns": len(d.get("turns", [])),
                    }
                )
            except Exception:
                continue
        return out


def _resolve_in(path, workspace: Path) -> Path:
    pp = Path(path)
    return pp if pp.is_absolute() else workspace.resolve() / path


def reconcile_fs(session: "Session", workspace) -> list[str]:
    """恢复时文件系统对账。

    直接命中“写 A 成功、写 B 崩了，恢复时以为都成了”的不闭环：扫描历史中标记为
    写入成功的工具结果，逐一校验对应文件当前是否真实存在于磁盘，缺失则给出提示，
    让 Agent 在恢复后重新确认而非盲目信任历史记录。
    """
    notes: list[str] = []
    ws = Path(workspace).resolve()
    seen: set[str] = set()
    for t in session.turns:
        if t.role != "tool":
            continue
        for m in _WRITE_OK_RE.finditer(t.content):
            p = _resolve_in(m.group(1), ws)
            key = str(p.resolve())
            if key in seen:
                continue
            seen.add(key)
            try:
                exists = p.exists()
            except Exception:
                exists = False
            if not exists:
                notes.append(
                    f"[恢复校验] 文件 {p} 在上次会话中标记为写入成功，但当前磁盘不存在，"
                    "可能上次未真正落盘或部分成功，请重新确认后再依赖它。"
                )
    return notes
