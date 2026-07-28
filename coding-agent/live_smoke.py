"""live_smoke：真实 API 端到端冒烟测试（需配置真实 API Key）。

只执行只读工具（fs_glob / file_read），不写任何文件，安全且可重复运行。

配置方式（任选其一）：
  - 环境变量：API_KEY（也可用 HY3_API_KEY / OPENAI_API_KEY）、API_BASE_URL、MODEL、PROVIDER
  - 或写入 coding-agent/.env：API_KEY=xxx

运行：python live_smoke.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from agent.config import Config
from agent.llm_client import LLMClient
from agent.agent import AgentEngine


PROMPT = (
    "请用 fs_glob 列出当前目录下的 Python 文件（模式 *.py），"
    "再用 file_read 读取 README.md 的前 10 行，"
    "最后用一句话说明这个项目是什么。"
)


def main() -> int:
    try:
        cfg = Config.load()
    except ValueError as e:
        print(f"[配置错误] {e}")
        print("请设置 API_KEY（或 HY3_API_KEY / OPENAI_API_KEY），可选 API_BASE_URL / MODEL / PROVIDER；")
        print("也可写入 coding-agent/.env（格式：API_KEY=xxx）。")
        return 1

    print(f"[config] model={cfg.model} provider={cfg.provider} base_url={cfg.base_url}")
    print(f"[config] workspace={cfg.workspace}")
    print(f"[live_smoke] prompt: {PROMPT}\n")

    client = LLMClient(
        base_url=cfg.base_url,
        api_key=cfg.api_key,
        model=cfg.model,
        reasoning_effort=cfg.reasoning_effort,
        provider=cfg.provider,
    )
    engine = AgentEngine(
        client=client,
        workspace=cfg.workspace,
        max_iter=8,
        auto_approve=True,
        skills_dir=cfg.skills_dir,
    )

    tool_calls = 0
    finals = 0
    for ev in engine.run(PROMPT, approve=True, stream=False):
        t = ev["type"]
        if t == "thinking":
            print(f"[thinking] {ev['content'][:200]}")
        elif t == "tool_call":
            tool_calls += 1
            print(f"[tool_call] {ev['name']} {ev['args']}")
        elif t == "tool_result":
            print(f"[tool_result] {ev['content'][:400]}")
        elif t == "final":
            finals += 1
            print(f"[final] {ev['content'][:800]}")
        elif t == "stop":
            print(f"[stop] {ev['content']}")

    print("\n=== summary ===")
    print(f"tool_calls={tool_calls} finals={finals}")
    ok = tool_calls >= 1 and finals >= 1
    print(f"LIVE_SMOKE: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
