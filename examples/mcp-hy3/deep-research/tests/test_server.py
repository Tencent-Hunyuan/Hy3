import pytest

from hy3_deep_research_mcp.server import mcp


@pytest.mark.asyncio
async def test_server_exposes_required_tools() -> None:
    tools = await mcp.list_tools()
    tools_by_name = {tool.name: tool for tool in tools}

    expected_names = {
        "search_web",
        "plan_research",
        "analyze_sources",
        "deep_research",
    }
    assert expected_names <= tools_by_name.keys()

    for name in expected_names:
        assert tools_by_name[name].description


@pytest.mark.asyncio
async def test_analyze_sources_has_structured_input_schema() -> None:
    tools = await mcp.list_tools()
    analyze_tool = next(tool for tool in tools if tool.name == "analyze_sources")

    schema = analyze_tool.inputSchema
    sources_schema = schema["properties"]["sources"]

    assert sources_schema["minItems"] == 1
    assert sources_schema["maxItems"] == 20
    assert sources_schema["items"]["$ref"] == "#/$defs/SearchResult"

    search_result_schema = schema["$defs"]["SearchResult"]
    assert set(search_result_schema["required"]) == {
        "source_id",
        "title",
        "url",
        "snippet",
    }
