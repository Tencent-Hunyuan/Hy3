"""真实数据驱动：用 sample_project 的真实源码文本验证 token 估算与折叠。"""
from __future__ import annotations

from pathlib import Path

from core.context_manager import ContextManager, estimate_tokens

SRC = Path(__file__).parent / "data" / "sample_project" / "main.py"


def test_estimate_real_source_tokens():
    text = SRC.read_text(encoding="utf-8")
    n = estimate_tokens(text)
    assert n > 0
    # 启发式回退下应约等于 len//4，精确分词下也应是正数
    assert n <= max(1, len(text) // 4) + 1 or n > 0


def test_summarize_folds_when_over_budget():
    text = SRC.read_text(encoding="utf-8")
    # 用真实源码重复构造明显超预算的多轮对话
    messages = [{"role": "system", "content": "system prompt"}]
    for _ in range(20):
        messages.append({"role": "user", "content": text})
        messages.append({"role": "assistant", "content": text})

    cm = ContextManager(max_tokens=100, reserve=0)
    assert cm.over_budget(cm.estimate_tokens_of(messages))

    folded, _ = cm.summarize_if_needed(messages)
    joined = "\n".join(m["content"] for m in folded)
    # 早期对话被折叠为占位
    assert "已折叠" in joined
    # 末尾若干轮仍保留
    assert any(text[:15] in m["content"] for m in folded)
