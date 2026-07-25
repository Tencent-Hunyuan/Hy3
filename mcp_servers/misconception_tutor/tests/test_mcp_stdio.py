from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def _json_result(result) -> dict[str, object]:
    if result.structuredContent:
        return result.structuredContent
    assert result.content
    return json.loads(result.content[0].text)


@pytest.mark.anyio
async def test_real_stdio_session_imports_and_browses_offline(tmp_path: Path) -> None:
    materials = tmp_path / "materials"
    materials.mkdir()
    document = materials / "lesson.md"
    document.write_text(
        "# Limits\nThe model context window and hosted input limit differ.",
        encoding="utf-8",
    )
    data_dir = tmp_path / "data"
    environment = {
        **{key: value for key, value in os.environ.items() if not key.startswith("HY3_")},
        "HY3_ALLOWED_ROOTS": str(materials),
        "HY3_STUDY_DATA_DIR": str(data_dir),
    }
    parameters = StdioServerParameters(
        command=sys.executable,
        args=["-m", "hy3_misconception_tutor"],
        env=environment,
    )

    async with stdio_client(parameters) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        tool_result = await session.list_tools()
        assert len(tool_result.tools) == 5

        imported = await session.call_tool(
            "hy3_tutor_import_materials",
            {
                "paths": [str(document)],
                "course": "Hy3",
                "tags": ["limits"],
            },
        )
        assert imported.isError is not True
        assert _json_result(imported)["imported_count"] == 1

        browsed = await session.call_tool(
            "hy3_tutor_browse_materials",
            {"query": "context limit", "course": "Hy3", "limit": 5},
        )
        assert browsed.isError is not True
        assert _json_result(browsed)["count"] == 1

        no_key = await session.call_tool(
            "hy3_tutor_explain",
            {"question": "context limit", "course": "Hy3"},
        )
        assert no_key.isError is True
        assert "HY3_API_KEY" in no_key.content[0].text
