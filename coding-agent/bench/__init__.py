"""Hy3 coding-agent benchmark 系统（借鉴 Pico 的核心设计原则）。

核心原则：
- 确定性：用 ScriptedModel（预定义工具调用序列）驱动真实 AgentEngine，不调任何真实 LLM
- Provider-free：核心实验不依赖任何 API
- 多维度：正确性 / 边界 / 恢复 / 持久契约
- Artifact 锁定：每次运行结果写入 JSON，可追溯、可对比
"""
import os
import sys

# 确保项目根（coding-agent）在 sys.path，便于导入 agent / tools / core / features
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from bench.harness import run_all  # noqa: E402
from bench.tasks import TASKS  # noqa: E402

__all__ = ["TASKS", "run_all"]
