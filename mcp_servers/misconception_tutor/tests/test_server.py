import pytest

from hy3_misconception_tutor.parsers import MaterialParseError
from hy3_misconception_tutor.security import MaterialSecurityError
from hy3_misconception_tutor.server import _as_tool_error, mcp


@pytest.mark.anyio
async def test_server_exposes_five_clear_tools() -> None:
    tools = await mcp.list_tools()
    by_name = {tool.name: tool for tool in tools}

    assert set(by_name) == {
        "hy3_tutor_import_materials",
        "hy3_tutor_browse_materials",
        "hy3_tutor_explain",
        "hy3_tutor_diagnose",
        "hy3_tutor_review_questions",
    }
    for tool in tools:
        assert tool.description
        assert tool.inputSchema["type"] == "object"
        assert tool.inputSchema["properties"]

    diagnose = by_name["hy3_tutor_diagnose"]
    assert "learner_explanation" in diagnose.inputSchema["properties"]
    assert diagnose.inputSchema["properties"]["learner_explanation"]["description"]


@pytest.mark.parametrize(
    "error",
    [
        MaterialSecurityError(r"outside root: C:\Users\private\secret.pdf"),
        MaterialParseError(r"cannot parse C:\Users\private\secret.pdf"),
    ],
)
def test_material_tool_errors_redact_local_absolute_paths(error: Exception) -> None:
    rendered = str(_as_tool_error(error))

    assert "C:\\Users\\private" not in rendered
    assert "secret.pdf" not in rendered
