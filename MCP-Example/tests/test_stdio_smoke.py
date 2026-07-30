"""MCP stdio protocol smoke tests."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"


def test_stdio_initialize_list_and_call() -> None:
    async def run_client() -> None:
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(SRC_DIR)
        parameters = StdioServerParameters(
            command=sys.executable,
            args=["-m", "hy3_population_mcp"],
            env=environment,
            cwd=PROJECT_ROOT,
        )

        async with (
            stdio_client(parameters) as (read_stream, write_stream),
            ClientSession(read_stream, write_stream) as session,
        ):
            initialize_result = await session.initialize()
            assert initialize_result.serverInfo.name == "hy3-population"

            tools_result = await session.list_tools()
            tool_names = {tool.name for tool in tools_result.tools}
            assert tool_names == {
                "list_population_datasets",
                "query_population_data",
                "compare_population_regions",
                "analyze_population_trend",
            }
            query_tool = next(
                tool for tool in tools_result.tools if tool.name == "query_population_data"
            )
            assert query_tool.description
            assert query_tool.inputSchema["properties"]["regions"]["description"]
            assert query_tool.inputSchema["properties"]["metrics"]["description"]

            discovery = await session.call_tool("list_population_datasets", {})
            assert not discovery.isError
            assert discovery.content

            query = await session.call_tool(
                "query_population_data",
                {
                    "regions": ["全国"],
                    "metrics": ["natural_growth_rate"],
                    "start_year": 2017,
                    "end_year": 2024,
                    "series_type": "yearbook_snapshot",
                },
            )
            assert not query.isError
            assert query.content

    asyncio.run(run_client())
