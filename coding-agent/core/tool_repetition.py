"""工具重复调用守卫：检测 agent 是否在同一参数上反复调用同一工具，避免死循环。"""
from __future__ import annotations

import json
from collections import deque
from dataclasses import dataclass


@dataclass
class RepetitionResult:
    triggered: bool
    reason: str = ""


def _stable_key(args: dict) -> str:
    try:
        return json.dumps(args, sort_keys=True, ensure_ascii=False)
    except Exception:
        return str(args)


class RepetitionGuard:
    def __init__(self, window: int = 4, threshold: int = 3) -> None:
        self.window = window
        self.threshold = threshold
        self._recent: deque[tuple[str, str]] = deque(maxlen=window)

    def check(self, name: str, args: dict) -> RepetitionResult:
        key = (name, _stable_key(args))
        self._recent.append(key)
        # 统计窗口内相同 key 的出现次数（含本次）
        count = sum(1 for k in self._recent if k == key)
        if count >= self.threshold:
            return RepetitionResult(
                triggered=True,
                reason=(
                    f"工具 {name} 在最近 {self.window} 次中以相同参数被调用 "
                    f"{count} 次，疑似死循环"
                ),
            )
        return RepetitionResult(triggered=False)

    def reset(self) -> None:
        self._recent.clear()
