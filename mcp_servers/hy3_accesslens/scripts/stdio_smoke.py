"""Run a real stdio MCP handshake, tool discovery, and deterministic tool call."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = PACKAGE_ROOT / "examples" / "site" / "before.html"


async def smoke() -> None:
    environment = os.environ.copy()
    environment["ACCESSLENS_ALLOWED_ROOTS"] = str(EXAMPLE.parent)
    parameters = StdioServerParameters(
        command=sys.executable,
        args=["-m", "hy3_accesslens"],
        env=environment,
    )
    async with stdio_client(parameters) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            tools = await session.list_tools()
            names = [tool.name for tool in tools.tools]
            expected = {
                "accesslens_scan_file",
                "accesslens_review_page",
                "accesslens_plan_fixes",
                "accesslens_compare_files",
            }
            if set(names) != expected:
                raise RuntimeError(f"Unexpected tools: {names}")
            result = await session.call_tool(
                "accesslens_scan_file", {"path": str(EXAMPLE)}
            )
            if result.isError or not result.content:
                raise RuntimeError("accesslens_scan_file failed")
            report = result.structuredContent or json.loads(result.content[0].text)
            print(json.dumps({
                "initialized": True,
                "tools": names,
                "source": report["source"],
                "finding_count": len(report["findings"]),
            }, indent=2))


if __name__ == "__main__":
    asyncio.run(smoke())
