"""core/context_manager.py 的测试。"""
from __future__ import annotations

from core.context_manager import ContextManager, estimate_tokens


def test_estimate_tokens_positive():
    assert estimate_tokens("hello world") > 0
    assert estimate_tokens("") == 0


def test_budget_and_over():
    cm = ContextManager(max_tokens=100, reserve=20)
    assert cm.budget() == 80
    assert not cm.over_budget(80)
    assert cm.over_budget(81)


def test_summarize_not_triggered_when_under():
    cm = ContextManager(max_tokens=10000, reserve=1000)
    msgs = [{"role": "user", "content": "short"}]
    out, used = cm.summarize_if_needed(msgs)
    assert out is msgs


def test_summarize_folds_when_over():
    cm = ContextManager(max_tokens=2000, reserve=0)
    # 构造长对话：大量中间消息超出预算
    msgs = [{"role": "system", "content": "sys"}]
    for _ in range(40):
        msgs.append({"role": "user", "content": "word " * 50})
    msgs.append({"role": "assistant", "content": "tail"})

    out, used = cm.summarize_if_needed(msgs)
    assert len(out) < len(msgs)  # 中间消息被折叠丢弃
    assert out[0]["role"] == "system"
    assert any("已折叠" in m.get("content", "") for m in out)
    assert out[-1]["role"] == "assistant"
    assert not cm.over_budget(used)


def test_folded_summary_retains_early_keyword():
    """回归此前的不闭环点：早期关键信息不应被整段丢弃。"""
    cm = ContextManager(max_tokens=2000, reserve=0)
    msgs = [{"role": "system", "content": "sys"}]
    # 早期一个含唯一关键标记的 user 消息
    msgs.append({"role": "user", "content": "READ_CONFIG_XYZ 请先读取配置"})
    for _ in range(40):
        msgs.append({"role": "user", "content": "word " * 50})
    msgs.append({"role": "assistant", "content": "tail"})

    out, _ = cm.summarize_if_needed(msgs)
    joined = "\n".join(m.get("content", "") for m in out)
    # 折叠摘要中仍保留早期关键标记（而非彻底消失）
    assert "READ_CONFIG_XYZ" in joined


def test_long_tool_result_is_truncated():
    """长工具结果会在超预算时被截断，避免挤掉后续高价值对话。"""
    cm = ContextManager(max_tokens=200, reserve=0, max_tool_tokens=10)
    big = "x" * 5000
    msgs = [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "现在调用工具"},
        {"role": "tool", "content": big},
        {"role": "assistant", "content": "tail"},
    ]
    out, _ = cm.summarize_if_needed(msgs)
    tool_msgs = [m for m in out if m.get("role") == "tool"]
    assert tool_msgs, "工具消息应保留"
    assert "已截断" in tool_msgs[0]["content"]
    # 截断后内容远短于原始
    assert len(tool_msgs[0]["content"]) < len(big)


def test_current_request_never_folded():
    """最后一个 user 消息（当前请求）必须始终原样保留。"""
    cm = ContextManager(max_tokens=1500, reserve=0)
    msgs = [{"role": "system", "content": "sys"}]
    for _ in range(30):
        msgs.append({"role": "user", "content": "word " * 50})
    # 当前请求（最后一个 user）带唯一标记
    msgs.append({"role": "user", "content": "CURRENT_REQUEST_MARKER 请修复登录"})
    out, _ = cm.summarize_if_needed(msgs)
    assert "CURRENT_REQUEST_MARKER" in "\n".join(m.get("content", "") for m in out)
    # 当前请求应出现在末尾附近（tail 中）
    assert out[-1]["content"] == "CURRENT_REQUEST_MARKER 请修复登录"
