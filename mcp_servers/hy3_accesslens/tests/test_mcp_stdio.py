import os
import sys
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


@pytest.mark.asyncio
async def test_mcp_client_can_discover_four_tools_and_scan_a_real_file(tmp_path: Path) -> None:
    page = tmp_path / "search.html"
    page.write_text(
        "<html lang='en'><head><title>Search</title></head>"
        "<body><button></button></body></html>",
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["ACCESSLENS_ALLOWED_ROOTS"] = str(tmp_path)
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "hy3_accesslens"],
        env=env,
    )

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            assert {tool.name for tool in tools.tools} == {
                "accesslens_compare_files",
                "accesslens_plan_fixes",
                "accesslens_review_page",
                "accesslens_scan_file",
            }
            assert all(tool.description for tool in tools.tools)
            assert all(tool.outputSchema for tool in tools.tools)

            result = await session.call_tool("accesslens_scan_file", {"path": str(page)})

    assert result.isError is False
    assert result.structuredContent is not None
    payload = result.structuredContent
    assert payload["findings"][0]["rule_id"] == "button-name"
