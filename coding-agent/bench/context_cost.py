"""成本实验：复用 ContextManager 估算，量化上下文压缩的 token / 成本节省。

定价（每 1M token，单位 USD）：
    input=2.0, cached=0.2, output=8.0
与 Pico 的 context_cost 思路一致：对比 3 个变体的成本，并做质量回归检测。
"""
from __future__ import annotations

from core.context_manager import ContextManager

from bench.metrics import _make_long_messages

PRICING = {"input": 2.0, "cached": 0.2, "output": 8.0}


def _cost(input_t: int, cached_t: int, output_t: int) -> float:
    return (
        input_t * PRICING["input"]
        + cached_t * PRICING["cached"]
        + output_t * PRICING["output"]
    ) / 1_000_000


def run_cost_experiment() -> dict:
    msgs = _make_long_messages()
    base = ContextManager(max_tokens=10**12, reserve=0)
    raw = base.estimate_tokens_of(msgs)
    cached = base.estimate_tokens_of([msgs[0]])  # system 部分视为缓存
    output_tokens = 200  # 假设固定输出预算

    full = ContextManager(max_tokens=200, reserve=0)
    llm_handoff = ContextManager(max_tokens=120, reserve=0)

    folded_full = full.summarize_if_needed(msgs, raw)[0]
    folded_llm = llm_handoff.summarize_if_needed(msgs, raw)[0]

    tokens_full = full.estimate_tokens_of(folded_full)
    tokens_llm = llm_handoff.estimate_tokens_of(folded_llm)

    variants = {
        "no_context_reduction": _cost(raw, cached, output_tokens),
        "full_orchestrator": _cost(tokens_full, cached, output_tokens),
        "full_orchestrator_with_llm_handoff": _cost(tokens_llm, cached, output_tokens),
    }

    # 质量回归检测：压缩后尾部仍保留关键信息
    quality_ok = any("word" in m["content"] for m in folded_full)
    base_cost = variants["no_context_reduction"]
    claimable = {k: (v < base_cost and quality_ok) for k, v in variants.items()}

    return {
        "raw_tokens": raw,
        "cached_tokens": cached,
        "output_tokens": output_tokens,
        "variant_cost_usd": {k: round(v, 6) for k, v in variants.items()},
        "quality_no_regression": quality_ok,
        "claimable_cost_win": claimable,
    }
