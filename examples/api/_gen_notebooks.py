#!/usr/bin/env python3
"""Generate .ipynb companions for each example script."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

EXAMPLES = [
    {
        "dir": "01_basic_chat",
        "notebook": "basic_chat.ipynb",
        "title": "01 – Basic Chat",
        "script": "basic_chat.py",
        "intro": "单轮 / 多轮对话。先设置环境变量 `HY3_API_KEY` / `HY3_BASE_URL` / `HY3_MODEL`。",
    },
    {
        "dir": "02_streaming",
        "notebook": "streaming.ipynb",
        "title": "02 – Streaming",
        "script": "streaming.py",
        "intro": "流式请求与逐 chunk 解析（SSE）。",
    },
    {
        "dir": "03_latency_compare",
        "notebook": "latency_compare.ipynb",
        "title": "03 – Latency Compare",
        "script": "latency_compare.py",
        "intro": "非流式 vs 流式：TTFT 与总耗时对比。",
    },
    {
        "dir": "04_tool_calling",
        "notebook": "tool_calling.ipynb",
        "title": "04 – Tool Calling",
        "script": "tool_calling.py",
        "intro": "一次工具调用 + 多轮工具循环。",
    },
    {
        "dir": "05_reasoning_mode",
        "notebook": "reasoning_mode.ipynb",
        "title": "05 – Reasoning Mode",
        "script": "reasoning_mode.py",
        "intro": "思考模式开 / 关对比（TokenHub 与本地参数不同）。",
    },
    {
        "dir": "06_error_handling",
        "notebook": "error_handling.ipynb",
        "title": "06 – Error Handling & Retry",
        "script": "error_handling.py",
        "intro": "超时 / 限流 / 网络错误的重试与退避。",
    },
]


def md_cell(source: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in source.splitlines()],
    }


def code_cell(source: str) -> dict:
    lines = [line + "\n" for line in source.splitlines()]
    if lines:
        lines[-1] = lines[-1].rstrip("\n")
        if not lines[-1].endswith("\n") and len(lines) > 1:
            # nbformat allows last line without newline; keep simple
            pass
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in source.splitlines()[:-1]]
        + ([source.splitlines()[-1]] if source.splitlines() else []),
    }


def build_notebook(ex: dict) -> dict:
    script_path = ROOT / ex["dir"] / ex["script"]
    code = script_path.read_text(encoding="utf-8")
    # Strip shebang for notebook readability
    if code.startswith("#!"):
        code = "\n".join(code.splitlines()[1:]).lstrip("\n")

    setup = '''import os
from pathlib import Path
import sys

# Ensure examples/api is on sys.path for `common`
API_ROOT = Path.cwd()
if (API_ROOT / "common").is_dir():
    sys.path.insert(0, str(API_ROOT))
elif (API_ROOT.parent / "common").is_dir():
    sys.path.insert(0, str(API_ROOT.parent))

# Uncomment / edit if not exported in the shell:
# os.environ["HY3_API_KEY"] = "sk-xxxx"
# os.environ["HY3_BASE_URL"] = "https://tokenhub.tencentmaas.com/v1"
# os.environ["HY3_MODEL"] = "hy3"

print("BASE_URL =", os.environ.get("HY3_BASE_URL"))
print("MODEL    =", os.environ.get("HY3_MODEL", "hy3"))
print("API_KEY  =", "set" if os.environ.get("HY3_API_KEY") else "MISSING")'''

    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python", "pygments_lexer": "ipython3"},
        },
        "cells": [
            md_cell(f"# {ex['title']}\n\n{ex['intro']}\n\n详见同目录 `README.md` 与 `{ex['script']}`。"),
            md_cell("## Setup"),
            code_cell(setup),
            md_cell("## Run example"),
            code_cell(code),
        ],
    }


def main() -> None:
    for ex in EXAMPLES:
        nb = build_notebook(ex)
        out = ROOT / ex["dir"] / ex["notebook"]
        out.write_text(json.dumps(nb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
