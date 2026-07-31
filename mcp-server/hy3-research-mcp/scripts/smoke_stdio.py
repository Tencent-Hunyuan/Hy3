"""Stdio smoke test: spawn the server as a real subprocess over stdio,
initialize an MCP session, and list tools.

Usage:
    python scripts/smoke_stdio.py

Requires the package to be installed (pip install -e .).
HY3_BASE_URL is set to a dummy value: listing tools does not contact Hy3.
"""

from __future__ import annotations

import asyncio
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run() -> int:
    env = dict(os.environ)
    env.setdefault("HY3_BASE_URL", "http://127.0.0.1:8000/v1")
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "hy3_research_mcp.server"],
        env=env,
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            names = sorted(t.name for t in tools.tools)
            print("tools exposed over stdio:", names)
            expected = {"analyze_document", "deep_research", "review_code", "web_search"}
            missing = expected - set(names)
            if missing:
                print("MISSING TOOLS:", missing)
                return 1
            print("stdio smoke test OK")
            return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(run()))
