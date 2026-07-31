#!/usr/bin/env python3
"""Generate demo output log for README / PR submission."""

from __future__ import annotations

import asyncio
import io
import os
import sys
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = Path(__file__).resolve().parent / "sample_data" / "research_topic.txt"
OUTPUT = ROOT / "demos" / "demo-output.txt"


async def run_demo() -> str:
    env = {
        "HY3_BASE_URL": os.environ.get("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
        "HY3_API_KEY": os.environ.get("HY3_API_KEY", "EMPTY"),
        "HY3_MODEL": os.environ.get("HY3_MODEL", "hy3"),
    }

    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "hy3_research_mcp.server"],
        env={**os.environ, **env},
    )

    lines: list[str] = [
        f"# hy3-research-assistant-mcp Demo Output",
        f"# Generated: {datetime.now().isoformat()}",
        "",
    ]

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            lines.append(f"Available tools: {[t.name for t in tools.tools]}")
            lines.append("")

            lines.append("=== Tool 1: search_web ===")
            r = await session.call_tool("search_web", {"query": "Tencent Hy3 MoE", "max_results": 3})
            lines.append(r.content[0].text[:600])
            lines.append("")

            lines.append("=== Tool 2: read_document ===")
            r = await session.call_tool("read_document", {"file_path": str(SAMPLE)})
            lines.append(r.content[0].text[:500])
            lines.append("")

            if os.environ.get("SKIP_HY3", "").lower() not in ("1", "true", "yes"):
                lines.append("=== Tool 3: deep_analyze (Hy3 API) ===")
                r = await session.call_tool(
                    "deep_analyze",
                    {
                        "topic": "MoE architecture advantages in LLMs",
                        "context": "Hy3 is 295B total, 21B active parameters.",
                        "reasoning_effort": "low",
                    },
                )
                lines.append(r.content[0].text[:800])
            else:
                lines.append("=== Tool 3: deep_analyze — SKIPPED (SKIP_HY3=1) ===")

    return "\n".join(lines)


def main() -> None:
    buf = io.StringIO()
    with redirect_stdout(buf), redirect_stderr(buf):
        text = asyncio.run(run_demo())
    log = buf.getvalue()

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(text + "\n\n--- stderr ---\n" + log, encoding="utf-8")
    print(f"Demo output saved to {OUTPUT}")
    print(text)


if __name__ == "__main__":
    main()
