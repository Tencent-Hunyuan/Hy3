from __future__ import annotations

from datetime import timedelta

import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from hy3_reproscope_mcp.config import Settings
from hy3_reproscope_mcp.server import SERVER_NAME, create_server


def test_create_server_does_not_require_api_key() -> None:
    server = create_server(Settings(HY3_API_KEY=None))

    assert server.name == SERVER_NAME
    assert "insufficient" in server.instructions.lower()


@pytest.mark.asyncio
async def test_mcp_initializes_and_lists_business_tools() -> None:
    server = create_server(Settings(HY3_API_KEY=None))

    async with create_connected_server_and_client_session(
        server,
        read_timeout_seconds=timedelta(seconds=10),
        raise_exceptions=True,
    ) as session:
        result = await session.list_tools()

    tools = {tool.name: tool for tool in result.tools}
    assert set(tools) == {
        "reproscope_assess_transfer",
        "reproscope_audit_repository",
        "reproscope_build_evidence_graph",
        "reproscope_build_transfer_graph",
        "reproscope_compare_results",
        "reproscope_extract_claims",
        "reproscope_extract_solution_profile",
        "reproscope_render_report",
        "reproscope_render_transfer_report",
        "reproscope_score_paper",
    }
    assert all(tool.description for tool in result.tools)
    assert all("ctx" not in tool.inputSchema["properties"] for tool in result.tools)
    assert set(tools["reproscope_build_evidence_graph"].inputSchema["required"]) == {
        "claims_artifact_path",
        "comparison_artifact_path",
        "score_artifact_path",
    }
    assert "evidence_graph_artifact_path" in tools["reproscope_render_report"].inputSchema["properties"]
    assert "claims_artifact_path" in tools["reproscope_compare_results"].inputSchema["properties"]
    assert "group_filters" in tools["reproscope_compare_results"].inputSchema["properties"]
    assert "group_by" in tools["reproscope_compare_results"].inputSchema["properties"]
    assert "group_filters" in tools["reproscope_score_paper"].inputSchema["properties"]
    assert "repository_audit_artifact_path" in tools["reproscope_score_paper"].inputSchema["properties"]
    assert tools["reproscope_extract_claims"].inputSchema["properties"]["domain_profile"]["default"] == "generic"
    assert "profile_request_source" in tools["reproscope_extract_claims"].inputSchema["properties"]
    assert set(tools["reproscope_assess_transfer"].inputSchema["required"]) == {
        "solution_paths",
        "target_context_paths",
        "solution_profile_artifact_path",
    }
    assert "repository_audit_artifact_path" in tools["reproscope_assess_transfer"].inputSchema["properties"]
    assert set(tools["reproscope_render_transfer_report"].inputSchema["required"]) == {
        "solution_profile_artifact_path",
        "transfer_assessment_artifact_path",
    }
    assert set(tools["reproscope_build_transfer_graph"].inputSchema["required"]) == {
        "solution_profile_artifact_path",
        "transfer_assessment_artifact_path",
    }
    assert "transfer_graph_artifact_path" in tools["reproscope_render_transfer_report"].inputSchema["properties"]
    assert set(tools["reproscope_audit_repository"].inputSchema["required"]) == {"repository_path"}
    assert tools["reproscope_audit_repository"].inputSchema["properties"]["max_python_files"]["default"] == 200
