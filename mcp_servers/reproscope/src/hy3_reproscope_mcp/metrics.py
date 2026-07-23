"""Deterministic reproduction metric aggregation and delta classification."""

from __future__ import annotations

from .loaders import LoadedBundle
from .models import (
    CompareReproductionResult,
    DifferenceSeverity,
    MetricComparisonStatus,
    ToolWarning,
)

NO_DIFFERENCE_MAX_PERCENT = 0.5
MINOR_DIFFERENCE_MAX_PERCENT = 2.0
MATERIAL_DIFFERENCE_MAX_PERCENT = 5.0


def compute_metric_differences(
    result: CompareReproductionResult,
    reproduction_bundle: LoadedBundle,
) -> None:
    """Replace model-proposed aggregates with values computed from loaded tabular data."""

    unresolved: list[str] = []
    undefined_relative: list[str] = []
    computed = False
    sources_by_id = {source.source_id: source for source in reproduction_bundle.sources}
    for comparison in result.metric_comparisons:
        comparison.reproduced_value = None
        comparison.reproduced_stddev = None
        comparison.sample_count = None
        comparison.absolute_delta = None
        comparison.relative_delta_percent = None
        comparison.severity = DifferenceSeverity.UNKNOWN
        source = sources_by_id.get(comparison.reproduction_source_id or "")
        stats = source.numeric_stats.get(comparison.reproduction_column or "") if source else None
        if not stats:
            comparison.computation_status = MetricComparisonStatus.UNMATCHED_REPRODUCTION_METRIC
            unresolved.append(comparison.metric)
            continue

        comparison.reproduced_value = float(stats["mean"])
        comparison.reproduced_stddev = float(stats["stddev"])
        comparison.sample_count = int(stats["count"])
        if comparison.paper_value is None:
            comparison.computation_status = MetricComparisonStatus.MISSING_PAPER_VALUE
            unresolved.append(comparison.metric)
            continue

        delta = comparison.reproduced_value - comparison.paper_value
        comparison.absolute_delta = round(delta, 6)
        if comparison.paper_value != 0:
            comparison.relative_delta_percent = round(delta / abs(comparison.paper_value) * 100, 4)
            comparison.severity = delta_severity(abs(comparison.relative_delta_percent))
        else:
            undefined_relative.append(comparison.metric)
        comparison.computation_status = MetricComparisonStatus.COMPUTED
        computed = True

    if computed:
        result.warnings.append(
            ToolWarning(
                code="METRIC_VALUES_RECALCULATED",
                message="Reproduction means, standard deviations, sample counts, and deltas were computed locally.",
            )
        )
    if undefined_relative:
        result.warnings.append(
            ToolWarning(
                code="RELATIVE_DELTA_UNDEFINED",
                message=(
                    "Relative deltas and severity are unknown because the paper value is zero: "
                    + ", ".join(sorted(set(undefined_relative)))
                ),
            )
        )
    if unresolved:
        result.warnings.append(
            ToolWarning(
                code="METRIC_MAPPING_UNRESOLVED",
                message="Could not deterministically compute metrics: " + ", ".join(sorted(set(unresolved))),
            )
        )


def delta_severity(relative_delta_percent: float) -> DifferenceSeverity:
    """Classify an absolute relative difference using documented fixed thresholds."""

    if relative_delta_percent <= NO_DIFFERENCE_MAX_PERCENT:
        return DifferenceSeverity.NONE
    if relative_delta_percent <= MINOR_DIFFERENCE_MAX_PERCENT:
        return DifferenceSeverity.MINOR
    if relative_delta_percent <= MATERIAL_DIFFERENCE_MAX_PERCENT:
        return DifferenceSeverity.MATERIAL
    return DifferenceSeverity.CRITICAL
