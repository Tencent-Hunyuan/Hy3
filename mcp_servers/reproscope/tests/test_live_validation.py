from __future__ import annotations

import pytest

from hy3_reproscope_mcp.config import Settings
from hy3_reproscope_mcp.models import ExtractClaimsResult
from hy3_reproscope_mcp.workspace import RunManifestWriter, Workspace
from scripts import run_live_validation


def test_tool_summary_reads_json_typed_run_manifest_by_path(tmp_path) -> None:
    settings = Settings(REPROSCOPE_WORKSPACE=tmp_path / "artifacts")
    workspace = Workspace(settings)
    result = ExtractClaimsResult(
        run_id="claims_test",
        summary="Synthetic claim extraction.",
    )
    lifecycle = RunManifestWriter(
        workspace,
        run_id=result.run_id,
        tool_name="reproscope_extract_claims",
    )
    lifecycle.mark_running()
    result.artifacts.append(
        workspace.write_json_artifact(
            result.run_id,
            "extract_claims.json",
            result.model_dump(mode="json", exclude={"artifacts"}),
        )
    )
    manifest_reference = lifecycle.mark_completed(result)
    assert manifest_reference.artifact_type == "json"

    summary = run_live_validation._tool_summary(workspace, result)

    assert summary["run_manifest"]["status"] == "completed"
    assert summary["run_manifest"]["status_history"] == ["created", "running", "completed"]
    assert summary["run_manifest"]["relative_path"].endswith("/run_manifest.json")
    assert len(summary["artifacts"]) == 2


@pytest.mark.asyncio
async def test_live_validation_rejects_version_mismatch_before_api_call(monkeypatch) -> None:
    monkeypatch.setenv(run_live_validation.LIVE_OPT_IN, "1")
    monkeypatch.setattr(run_live_validation, "version", lambda _: "0.4.0")

    with pytest.raises(RuntimeError, match="Source and installed distribution versions differ"):
        await run_live_validation._run()
