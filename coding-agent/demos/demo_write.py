"""Demo 2：写操作端到端（真实 API）。

在临时 workspace 创建 hello.py 并运行验证，覆盖 写文件 + 执行命令 的完整链路。
仅用于演示，不影响项目代码；运行后临时目录可忽略。

配置方式（任选其一）：
  - 环境变量：API_KEY（或 HY3_API_KEY / OPENAI_API_KEY）、API_BASE_URL、MODEL、PROVIDER
  - 或写入 coding-agent/.env：API_KEY=xxx
运行：python demos/demo_write.py
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agent.config import Config
from agent.llm_client import LLMClient
from agent.agent import AgentEngine


PROMPT = (
    "请在当前工作区创建一个文件 hello.py，内容为打印 'Hello, Hy3!'。"
    "然后用 shell 运行 `python hello.py` 验证输出。"
)


def main() -> int:
    try:
        cfg = Config.load()
    except ValueError as e:
        print(f"[配置错误] {e}")
        print("请设置 API_KEY（或 HY3_API_KEY / OPENAI_API_KEY），可选 API_BASE_URL / MODEL / PROVIDER；")
        print("也可写入 coding-agent/.env（格式：API_KEY=xxx）。")
        return 1

    ws = Path(tempfile.mkdtemp(prefix="hy3_demo_"))
    print(f"[demo_write] workspace={ws}")
    print(f"[config] model={cfg.model} provider={cfg.provider} base_url={cfg.base_url}")
    print(f"[demo_write] prompt: {PROMPT}\n")

    client = LLMClient(
        base_url=cfg.base_url,
        api_key=cfg.api_key,
        model=cfg.model,
        reasoning_effort=cfg.reasoning_effort,
        provider=cfg.provider,
    )
    engine = AgentEngine(
        client=client,
        workspace=ws,
        max_iter=10,
        auto_approve=True,
        skills_dir=cfg.skills_dir,
    )

    tool_calls = 0
    finals = 0
    for ev in engine.run(PROMPT, approve=True, stream=False):
        t = ev["type"]
        if t == "tool_call":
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
    print(f"tool_calls={tool_calls} finals={finals} hello_exists={(ws / 'hello.py').exists()}")
    ok = tool_calls >= 1 and finals >= 1 and (ws / "hello.py").exists()
    print(f"DEMO_WRITE: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
