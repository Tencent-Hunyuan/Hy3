"""入口：解析命令行参数，加载配置，启动 CLI REPL。"""
from __future__ import annotations

import argparse
import sys

from agent.cli import start
from agent.config import Config


def main() -> None:
    p = argparse.ArgumentParser(
        description="Hy3 Coding Agent —— 本地 CLI 编程助手（OpenAI 兼容 API 驱动）"
    )
    p.add_argument("--workspace", default=None, help="工作目录（相对或绝对）")
    p.add_argument("--max-iter", type=int, default=None, help="单轮最大工具步数")
    p.add_argument("--model", default=None, help="模型名，如 hy3")
    p.add_argument("--base-url", default=None, help="OpenAI 兼容 API 地址")
    p.add_argument("--api-key", default=None, help="API Key")
    p.add_argument("--reasoning-effort", default=None, help="推理强度 no_think/low/high")
    p.add_argument("--auto", action="store_true", help="自动批准文件写入与危险命令")
    p.add_argument("--version", action="store_true", help="显示版本并退出")
    args = p.parse_args()

    if args.version:
        print("hy3-coding-agent 0.1.0")
        return

    overrides = {}
    if args.workspace:
        overrides["workspace"] = args.workspace
    if args.max_iter is not None:
        overrides["max_iter"] = args.max_iter
    if args.model:
        overrides["model"] = args.model
    if args.base_url:
        overrides["base_url"] = args.base_url
    if args.api_key:
        overrides["api_key"] = args.api_key
    if args.reasoning_effort:
        overrides["reasoning_effort"] = args.reasoning_effort
    overrides["auto_approve"] = args.auto

    try:
        config = Config.load(**overrides)
    except ValueError as e:
        print(f"配置错误: {e}", file=sys.stderr)
        sys.exit(1)

    start(config)


if __name__ == "__main__":
    main()
