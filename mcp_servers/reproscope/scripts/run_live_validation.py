"""Run the synthetic ReproScope workflow against a real Hy3 endpoint."""

from __future__ import annotations

import asyncio
import json
import os
from importlib.metadata import version
from pathlib import Path
from typing import Any

from hy3_reproscope_mcp.config import Settings
from hy3_reproscope_mcp.server import AppContext
from hy3_reproscope_mcp.tools import (
    build_evidence_graph,
    compare_results,
    extract_claims,
    render_report,
    score_paper,
)

LIVE_OPT_IN = "REPROSCOPE_RUN_LIVE"


def _artifact_path(result: Any) -> str:
    if not result.artifacts:
        raise RuntimeError(f"{type(result).__name__} did not produce an artifact.")
    return result.artifacts[0].relative_path


async def _run() -> dict[str, Any]:
    if os.getenv(LIVE_OPT_IN) != "1":
        raise RuntimeError(f"Set {LIVE_OPT_IN}=1 to enable the real Hy3 validation run.")

    settings = Settings()
    settings.require_api_key()
    project_root = Path(__file__).resolve().parents[1]
    paper_path = project_root / "examples" / "sample_paper.md"
    results_path = project_root / "examples" / "sample_results.csv"
    log_path = project_root / "examples" / "sample_train.log"
    app = AppContext(settings=settings)

    try:
        claims = await extract_claims(
            app,
            paper_paths=[str(paper_path)],
            focus="primary metrics, baselines, ablations, and missing reproduction details",
        )
        comparison = await compare_results(
            app,
            paper_paths=[str(paper_path)],
            reproduction_paths=[str(results_path), str(log_path)],
            metric_hints=["accuracy", "latency_ms"],
        )
        score = await score_paper(
            app,
            paper_paths=[str(paper_path)],
            reproduction_paths=[str(results_path), str(log_path)],
            rubric_focus=["baseline fairness", "statistical reporting", "implementation transparency"],
            claims_artifact_path=_artifact_path(claims),
            comparison_artifact_path=_artifact_path(comparison),
        )
        graph = build_evidence_graph(
            app,
            claims_artifact_path=_artifact_path(claims),
            comparison_artifact_path=_artifact_path(comparison),
            score_artifact_path=_artifact_path(score),
        )
        report = render_report(
            app,
            claims_artifact_path=_artifact_path(claims),
            comparison_artifact_path=_artifact_path(comparison),
            score_artifact_path=_artifact_path(score),
            evidence_graph_artifact_path=_artifact_path(graph),
            title="Synthetic Reproduction Study Reliability Audit",
        )
    finally:
        await app.close()

    metric_summary = [
        {
            "metric": metric.metric,
            "status": metric.computation_status.value,
            "reproduced_value": metric.reproduced_value,
            "sample_count": metric.sample_count,
            "absolute_delta": metric.absolute_delta,
            "relative_delta_percent": metric.relative_delta_percent,
            "severity": metric.severity.value,
        }
        for metric in comparison.metric_comparisons
    ]
    return {
        "status": "passed",
        "package_version": version("hy3-reproscope-mcp"),
        "mcp_version": version("mcp"),
        "provider": settings.resolved_api_provider(),
        "model": settings.hy3_model,
        "tools": {
            "extract_claims": {
                "run_id": claims.run_id,
                "claim_count": len(claims.core_claims),
                "setting_count": len(claims.experiment_settings),
                "artifact": _artifact_path(claims),
            },
            "compare_results": {
                "run_id": comparison.run_id,
                "metrics": metric_summary,
                "artifact": _artifact_path(comparison),
            },
            "score_paper": {
                "run_id": score.run_id,
                "overall_score": score.overall_score,
                "band": score.reliability_band.value,
                "rubric_coverage": score.rubric_coverage,
                "artifact": _artifact_path(score),
            },
            "build_evidence_graph": {
                "run_id": graph.run_id,
                "validated": graph.graph_validated,
                "node_count": len(graph.nodes),
                "edge_count": len(graph.edges),
                "artifact": _artifact_path(graph),
            },
            "render_report": {
                "run_id": report.run_id,
                "artifact": report.report_path,
                "evidence_graph_run_id": report.evidence_graph_run_id,
            },
        },
    }


def main() -> None:
    print(json.dumps(asyncio.run(_run()), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
