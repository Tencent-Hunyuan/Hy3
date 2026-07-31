"""Demo client — verifies MCP server tools without a full AI client."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER_DIR = Path(__file__).resolve().parent.parent
SAMPLE_FILE = Path(__file__).resolve().parent / "sample_data" / "research_topic.txt"


async def main() -> None:
    env = {
        "HY3_BASE_URL": os.environ.get("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
        "HY3_API_KEY": os.environ.get("HY3_API_KEY", "EMPTY"),
        "HY3_MODEL": os.environ.get("HY3_MODEL", "hy3"),
    }

    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "hy3_research_mcp.server"],
        env={**os.environ, **env},
        cwd=str(SERVER_DIR / "src"),
    )

    print("Connecting to hy3-research-assistant-mcp via stdio...")
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            tool_names = [t.name for t in tools.tools]
            print(f"Available tools: {tool_names}\n")

            print("=== 1. search_web ===")
            result = await session.call_tool(
                "search_web",
                {"query": "Hy3 Tencent Hunyuan MoE model", "max_results": 3},
            )
            print(result.content[0].text[:800], "...\n")

            print("=== 2. read_document ===")
            result = await session.call_tool(
                "read_document",
                {"file_path": str(SAMPLE_FILE)},
            )
            print(result.content[0].text[:400], "...\n")

            if os.environ.get("SKIP_HY3", "").lower() in ("1", "true", "yes"):
                print("SKIP_HY3=1 — skipping Hy3 API calls (search + read verified)")
                return

            print("=== 3. deep_analyze (requires Hy3 endpoint) ===")
            result = await session.call_tool(
                "deep_analyze",
                {
                    "topic": "What are the advantages of MoE architecture in LLMs?",
                    "context": "Hy3 is a 295B MoE model with 21B active parameters.",
                    "reasoning_effort": "low",
                },
            )
            print(result.content[0].text[:600], "...\n")

            print("Demo complete.")


if __name__ == "__main__":
    asyncio.run(main())
