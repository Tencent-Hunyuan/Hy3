from __future__ import annotations

import pytest

from hy3_reproscope_mcp.config import Settings
from hy3_reproscope_mcp.errors import ArtifactLineageError, PathPolicyError
from hy3_reproscope_mcp.server import AppContext
from hy3_reproscope_mcp.tools import render_report
from hy3_reproscope_mcp.workspace import Workspace


def _settings(tmp_path) -> Settings:
    return Settings(
        REPROSCOPE_ALLOWED_ROOTS=str(tmp_path),
        REPROSCOPE_WORKSPACE=tmp_path / "artifacts",
    )


def _citation(source_id: str, locator: str = "L1") -> dict[str, str]:
    return {
        "source_id": source_id,
        "support": "mentions",
        "locator": locator,
        "rationale": "Grounded in the supplied evidence.",
    }


def _source(source_id: str, content_hash: str) -> dict[str, str]:
    is_paper = source_id.startswith("paper_")
    return {
        "source_id": source_id,
        "source_path": "paper.md" if is_paper else "results.csv",
        "source_type": "markdown" if is_paper else "csv",
        "content_hash": content_hash,
    }


def test_render_report_reads_validated_artifacts_and_writes_markdown(tmp_path) -> None:
    settings = _settings(tmp_path)
    workspace = Workspace(settings)
    claims_artifact = workspace.write_json_artifact(
        "claims_test",
        "extract_claims.json",
        {
            "run_id": "claims_test",
            "sources": [_source("paper_1", "a" * 64)],
            "summary": "The paper reports one main result.",
            "core_claims": [
                {
                    "claim_id": "claim_1",
                    "claim_type": "main_result",
                    "statement": "Accuracy reaches 0.91 on Dataset-A.",
                    "reported_value": "0.91",
                    "citations": [_citation("paper_1")],
                    "reproducibility_impact": "Primary result.",
                }
            ],
            "experiment_settings": [
                {
                    "name": "training budget",
                    "value": "100 epochs",
                    "disclosed": True,
                    "citations": [_citation("paper_1")],
                }
            ],
            "evidence_quality_notes": ["Per-seed scores are not reported."],
            "missing_details": [
                {
                    "item": "package versions",
                    "impact": "The software environment cannot be reconstructed exactly.",
                    "severity": "material",
                    "citations": [_citation("paper_1")],
                }
            ],
        },
    )
    comparison_artifact = workspace.write_json_artifact(
        "compare_test",
        "compare_results.json",
        {
            "run_id": "compare_test",
            "sources": [_source("paper_1", "a" * 64), _source("repro_1", "b" * 64)],
            "summary": "The reproduced mean is lower.",
            "metric_comparisons": [
                {
                    "metric": "accuracy",
                    "paper_value": 0.91,
                    "reproduced_value": 0.876,
                    "reproduced_stddev": 0.01,
                    "sample_count": 5,
                    "absolute_delta": -0.034,
                    "relative_delta_percent": -3.7363,
                    "computation_status": "computed",
                    "severity": "material",
                    "conclusion": "The central result is only partially reproduced.",
                    "citations": [_citation("paper_1"), _citation("repro_1", "L1-L20")],
                }
            ],
            "conclusion_stability": "The conclusion is weakened.",
            "unresolved_questions": ["Would the gap persist across all five seeds?"],
        },
    )
    score_artifact = workspace.write_json_artifact(
        "score_test",
        "reliability_score.json",
        {
            "run_id": "score_test",
            "sources": [_source("paper_1", "a" * 64), _source("repro_1", "b" * 64)],
            "overall_score": 68,
            "reliability_band": "moderate",
            "conclusion_confidence": 0.75,
            "assessment_scope": "paper_and_reproduction",
            "evidence_coverage": 0.8,
            "rubric_coverage": 1,
            "summary": "The paper is moderately reliable but incompletely reproducible.",
            "dimensions": [
                {
                    "name": "reproduction_result_agreement",
                    "score": 65,
                    "weight": 0.3,
                    "rationale": "The reproduced mean is lower than reported.",
                    "citations": [_citation("repro_1", "L1-L20")],
                }
            ],
            "reproduction_verdict": "Partially reproduced.",
            "experimental_rigor_verdict": "Important setup details are missing.",
            "major_strengths": ["Core metric is clearly stated."],
            "major_risks": ["Package versions are missing."],
            "recommended_checks": ["Repeat all reported seeds."],
        },
    )

    result = render_report(
        AppContext(settings=settings),
        claims_artifact_path=claims_artifact.relative_path,
        comparison_artifact_path=comparison_artifact.relative_path,
        score_artifact_path=score_artifact.relative_path,
        title="Dataset-A reliability audit",
    )

    report_path = settings.reproscope_workspace / result.report_path
    report = report_path.read_text(encoding="utf-8")
    assert result.run_id.startswith("report_")
    assert result.source_run_ids == ["claims_test", "compare_test", "score_test"]
    assert "# Dataset-A reliability audit" in report
    assert "-3.736%" in report
    assert "[paper_1@L1]" in report
    assert "100 epochs" in report
    assert "Would the gap persist across all five seeds?" in report
    assert "## Source inventory" in report
    assert "`" + "b" * 64 + "`" in report
    assert "Metric aggregates and the final weighted score are calculated deterministically" in report


def test_render_report_rejects_mismatched_source_lineage(tmp_path) -> None:
    settings = _settings(tmp_path)
    workspace = Workspace(settings)
    claims = workspace.write_json_artifact(
        "claims_test",
        "extract_claims.json",
        {
            "run_id": "claims_test",
            "summary": "Claims.",
            "sources": [_source("paper_1", "a" * 64)],
        },
    )
    comparison = workspace.write_json_artifact(
        "compare_test",
        "compare_results.json",
        {
            "run_id": "compare_test",
            "summary": "Comparison.",
            "conclusion_stability": "Unclear.",
            "sources": [_source("paper_1", "c" * 64), _source("repro_1", "b" * 64)],
        },
    )
    score = workspace.write_json_artifact(
        "score_test",
        "reliability_score.json",
        {
            "run_id": "score_test",
            "overall_score": None,
            "reliability_band": "insufficient",
            "conclusion_confidence": 0.2,
            "summary": "Insufficient.",
            "dimensions": [
                {
                    "name": "reproduction_result_agreement",
                    "score": None,
                    "assessment_status": "insufficient_evidence",
                    "rationale": "Insufficient.",
                }
            ],
            "reproduction_verdict": "Insufficient.",
            "experimental_rigor_verdict": "Insufficient.",
            "sources": [_source("paper_1", "a" * 64), _source("repro_1", "b" * 64)],
        },
    )

    with pytest.raises(ArtifactLineageError, match="does not match"):
        render_report(
            AppContext(settings=settings),
            claims_artifact_path=claims.relative_path,
            comparison_artifact_path=comparison.relative_path,
            score_artifact_path=score.relative_path,
            title="Mismatched audit",
        )


def test_workspace_rejects_report_input_outside_artifact_root(tmp_path) -> None:
    settings = _settings(tmp_path)
    outside = tmp_path / "outside.json"
    outside.write_text("{}", encoding="utf-8")

    with pytest.raises(PathPolicyError, match="outside REPROSCOPE_WORKSPACE"):
        Workspace(settings).read_json_artifact(str(outside))
