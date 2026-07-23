from __future__ import annotations

import pytest

from hy3_reproscope_mcp.config import Settings
from hy3_reproscope_mcp.loaders import load_sources
from hy3_reproscope_mcp.metrics import compute_metric_differences
from hy3_reproscope_mcp.models import CompareReproductionResult, MetricComparison


def test_zero_paper_value_keeps_relative_delta_and_severity_unknown(tmp_path) -> None:
    result_path = tmp_path / "results.csv"
    result_path.write_text("accuracy\n0.2\n0.4\n", encoding="utf-8")
    bundle = load_sources(
        [str(result_path)],
        role="reproduction",
        settings=Settings(REPROSCOPE_ALLOWED_ROOTS=str(tmp_path)),
        source_id_prefix="repro",
    )
    result = CompareReproductionResult(
        run_id="compare_test",
        summary="Zero-valued paper baseline.",
        metric_comparisons=[
            MetricComparison(
                metric="accuracy",
                reproduction_source_id="repro_1",
                reproduction_column="accuracy",
                paper_value=0,
                severity="critical",
                conclusion="The model-proposed severity must be replaced.",
            )
        ],
        conclusion_stability="Relative change is undefined.",
    )

    compute_metric_differences(result, bundle)

    comparison = result.metric_comparisons[0]
    assert comparison.reproduced_value == pytest.approx(0.3)
    assert comparison.absolute_delta == pytest.approx(0.3)
    assert comparison.relative_delta_percent is None
    assert comparison.severity.value == "unknown"
    assert comparison.computation_status.value == "computed"
    assert any(warning.code == "RELATIVE_DELTA_UNDEFINED" for warning in result.warnings)


def test_unmatched_metric_does_not_keep_model_proposed_severity(tmp_path) -> None:
    result_path = tmp_path / "results.csv"
    result_path.write_text("accuracy\n0.8\n", encoding="utf-8")
    bundle = load_sources(
        [str(result_path)],
        role="reproduction",
        settings=Settings(REPROSCOPE_ALLOWED_ROOTS=str(tmp_path)),
        source_id_prefix="repro",
    )
    result = CompareReproductionResult(
        run_id="compare_test",
        summary="Missing mapped column.",
        metric_comparisons=[
            MetricComparison(
                metric="f1",
                reproduction_source_id="repro_1",
                reproduction_column="missing_column",
                paper_value=0.7,
                severity="critical",
                conclusion="The mapping is unresolved.",
            )
        ],
        conclusion_stability="Insufficient evidence.",
    )

    compute_metric_differences(result, bundle)

    comparison = result.metric_comparisons[0]
    assert comparison.severity.value == "unknown"
    assert comparison.computation_status.value == "unmatched_reproduction_metric"
