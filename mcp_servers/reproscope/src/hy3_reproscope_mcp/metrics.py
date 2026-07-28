"""Deterministic reproduction metric aggregation and delta classification."""

from __future__ import annotations

from .loaders import LoadedBundle
from .metric_registry import (
    canonical_metric_name,
    normalize_paper_value,
    resolve_scale,
    scales_are_compatible,
)
from .models import (
    CompareReproductionResult,
    DifferenceSeverity,
    MetricComparisonStatus,
    MetricScale,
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

    unresolved_mappings: list[str] = []
    undefined_relative: list[str] = []
    undefined_db_relative: list[str] = []
    unsafe_aggregations: list[str] = []
    alias_mismatches: list[str] = []
    unresolved_scales: list[str] = []
    incompatible_scales: list[str] = []
    scale_conversions: list[str] = []
    computed = False
    sources_by_id = {source.source_id: source for source in reproduction_bundle.sources}
    for comparison in result.metric_comparisons:
        suggested_paper_scale = comparison.paper_scale
        comparison.reproduced_value = None
        comparison.reproduced_stddev = None
        comparison.sample_count = None
        comparison.normalized_paper_value = None
        comparison.absolute_delta = None
        comparison.relative_delta_percent = None
        comparison.severity = DifferenceSeverity.UNKNOWN
        comparison.canonical_metric = None
        comparison.paper_scale = MetricScale.UNKNOWN
        comparison.reproduction_scale = MetricScale.UNKNOWN
        comparison.normalized_scale = MetricScale.UNKNOWN
        comparison.scale_conversion = None
        source = sources_by_id.get(comparison.reproduction_source_id or "")
        if source and source.ambiguous_group_columns:
            comparison.computation_status = MetricComparisonStatus.AMBIGUOUS_REPRODUCTION_GROUP
            comparison.conclusion = (
                "Local aggregation was not performed because the mapped source contains multiple experiment groups."
            )
            group_description = ", ".join(
                f"{column}={list(source.group_values[column])}" for column in source.ambiguous_group_columns
            )
            unsafe_aggregations.append(f"{comparison.metric} ({source.source_id}: {group_description})")
            continue
        reproduction_column = comparison.reproduction_column or ""
        stats = source.numeric_stats.get(reproduction_column) if source else None
        if not stats:
            comparison.computation_status = MetricComparisonStatus.UNMATCHED_REPRODUCTION_METRIC
            unresolved_mappings.append(comparison.metric)
            continue

        paper_metric = canonical_metric_name(comparison.metric)
        reproduction_metric = canonical_metric_name(reproduction_column)
        if paper_metric and reproduction_metric and paper_metric != reproduction_metric:
            comparison.computation_status = MetricComparisonStatus.METRIC_ALIAS_MISMATCH
            comparison.conclusion = (
                "Local comparison was not performed because the paper metric and reproduction column map to "
                "different registered metrics."
            )
            alias_mismatches.append(f"{comparison.metric}->{reproduction_column}")
            continue
        comparison.canonical_metric = paper_metric or reproduction_metric
        comparison.reproduced_value = float(stats["mean"])
        comparison.reproduced_stddev = float(stats["stddev"])
        comparison.sample_count = int(stats["count"])
        reproduction_resolution = resolve_scale(
            metric_name=reproduction_column,
            unit=None,
            minimum=float(stats["min"]),
            maximum=float(stats["max"]),
        )
        comparison.reproduction_scale = reproduction_resolution.scale
        if comparison.paper_value is None:
            comparison.computation_status = MetricComparisonStatus.MISSING_PAPER_VALUE
            comparison.normalized_scale = comparison.reproduction_scale
            unresolved_mappings.append(comparison.metric)
            continue

        paper_resolution = resolve_scale(
            metric_name=comparison.metric,
            unit=comparison.unit,
            minimum=comparison.paper_value,
            maximum=comparison.paper_value,
            suggested=suggested_paper_scale,
        )
        comparison.paper_scale = paper_resolution.scale
        if comparison.paper_scale is MetricScale.UNKNOWN or comparison.reproduction_scale is MetricScale.UNKNOWN:
            comparison.computation_status = MetricComparisonStatus.UNRESOLVED_METRIC_SCALE
            comparison.conclusion = (
                "Local comparison was not performed because the paper or reproduction metric scale is unresolved."
            )
            unresolved_scales.append(
                f"{comparison.metric} (paper={comparison.paper_scale.value}, "
                f"reproduction={comparison.reproduction_scale.value})"
            )
            continue
        if not scales_are_compatible(comparison.paper_scale, comparison.reproduction_scale):
            comparison.computation_status = MetricComparisonStatus.INCOMPATIBLE_METRIC_SCALE
            comparison.conclusion = (
                "Local comparison was not performed because the paper and reproduction metric scales are not "
                "safely convertible."
            )
            incompatible_scales.append(
                f"{comparison.metric} ({comparison.paper_scale.value}->{comparison.reproduction_scale.value})"
            )
            continue

        comparison.normalized_paper_value, comparison.scale_conversion = normalize_paper_value(
            comparison.paper_value,
            paper_scale=comparison.paper_scale,
            reproduction_scale=comparison.reproduction_scale,
        )
        comparison.normalized_scale = comparison.reproduction_scale
        if comparison.scale_conversion:
            scale_conversions.append(f"{comparison.metric} ({comparison.scale_conversion})")

        delta = comparison.reproduced_value - comparison.normalized_paper_value
        comparison.absolute_delta = round(delta, 6)
        if comparison.normalized_scale is MetricScale.DECIBEL:
            undefined_db_relative.append(comparison.metric)
        elif comparison.normalized_paper_value != 0:
            comparison.relative_delta_percent = round(delta / abs(comparison.normalized_paper_value) * 100, 4)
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
    if undefined_db_relative:
        result.warnings.append(
            ToolWarning(
                code="DB_RELATIVE_DELTA_UNDEFINED",
                message=(
                    "Only absolute dB deltas were computed; relative percentages and severity are undefined: "
                    + ", ".join(sorted(set(undefined_db_relative)))
                ),
            )
        )
    if unsafe_aggregations:
        message = (
            "Whole-column metric aggregation was blocked because the mapped source contains multiple dataset, "
            "split, scenario, or method groups: " + "; ".join(sorted(set(unsafe_aggregations)))
        )
        result.warnings.append(
            ToolWarning(
                code="UNSAFE_METRIC_AGGREGATION_BLOCKED",
                message=message,
            )
        )
        result.unresolved_questions.append(
            "Filter each reproduction result file to one dataset/split/scenario/method group before comparison."
        )
    if alias_mismatches:
        result.warnings.append(
            ToolWarning(
                code="METRIC_ALIAS_MISMATCH",
                message=(
                    "Registered paper metrics do not match the mapped reproduction columns: "
                    + ", ".join(sorted(set(alias_mismatches)))
                ),
            )
        )
    if unresolved_scales:
        result.warnings.append(
            ToolWarning(
                code="METRIC_SCALE_UNRESOLVED",
                message="Could not determine compatible metric scales: " + "; ".join(sorted(set(unresolved_scales))),
            )
        )
    if incompatible_scales:
        result.warnings.append(
            ToolWarning(
                code="METRIC_SCALE_INCOMPATIBLE",
                message=(
                    "Automatic linear/dB conversion is disabled because the transformation is metric-dependent: "
                    + ", ".join(sorted(set(incompatible_scales)))
                ),
            )
        )
    if scale_conversions:
        result.warnings.append(
            ToolWarning(
                code="METRIC_SCALE_CONVERTED",
                message=(
                    "Paper values were deterministically converted to the reproduction scale: "
                    + ", ".join(sorted(set(scale_conversions)))
                ),
            )
        )
    if unresolved_mappings:
        result.warnings.append(
            ToolWarning(
                code="METRIC_MAPPING_UNRESOLVED",
                message=("Could not deterministically compute metrics: " + ", ".join(sorted(set(unresolved_mappings)))),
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
