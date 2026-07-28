"""真实 LLM 冒烟测试（默认指向 Hy3 网关）。

这是此前“测试只覆盖确定性逻辑、测不出真模型边界”的直接补强：用真实 API
跑一次只读多步骤流程。无 API Key 时自动跳过，不拖累 CI。

环境变量：
- API_KEY（必填，否则跳过）
- 可选：API_BASE_URL / MODEL / PROVIDER（默认取 config 的 Hy3 网关与 hy3 模型）
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

# 让 pytest 也能从项目根导入 config / agent（pytest 默认把 tests/ 而非根目录加入 sys.path）
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

pytestmark = pytest.mark.skipif(
    not os.getenv("API_KEY"), reason="需要 API_KEY 才跑真实 API（指向 Hy3 网关）"
)

from agent.agent import AgentEngine  # noqa: E402
from agent.llm_client import LLMClient  # noqa: E402
from agent.config import Config  # noqa: E402


def test_live_smoke_readonly(tmp_path):
    cfg = Config.load()  # 默认 MODEL=hy3、BASE_URL=tokenhub-intl.../v1
    client = LLMClient(cfg)
    engine = AgentEngine(client, tmp_path, auto_approve=True)
    events = list(engine.run("列出当前目录下的文件，并读取 README 告诉我它的第一行大致在说什么"))
    finals = [e["content"] for e in events if e["type"] == "final"]
    tool_results = [e for e in events if e["type"] == "tool_result"]
    assert finals, "真实 API 应产出 final"
    assert tool_results, "应至少调用一次工具（列表/读取）"
    assert any(
        e["status"] != "error" for e in tool_results
    ), "工具调用不应全部失败"
