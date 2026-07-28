"""Deterministic Markdown report rendering for completed ReproScope runs."""

from __future__ import annotations

from collections.abc import Iterable

from .models import (
    ArtifactAuditEntry,
    BuildEvidenceGraphResult,
    CompareReproductionResult,
    EvidenceCitation,
    ExtractClaimsResult,
    ReliabilityScoreResult,
)


def render_markdown_report(
    *,
    title: str,
    claims: ExtractClaimsResult,
    comparison: CompareReproductionResult,
    score: ReliabilityScoreResult,
    graph: BuildEvidenceGraphResult | None = None,
    artifact_inventory: list[ArtifactAuditEntry],
) -> str:
    lines = [
        f"# {_inline(title)}",
        "",
        "## Executive summary",
        "",
        score.summary,
        "",
        "| Overall score | Reliability band | Confidence | Evidence coverage | Rubric coverage | Assessment scope |",
        "| ---: | --- | ---: | ---: | ---: | --- |",
        (
            f"| {_score(score.overall_score)} | {score.reliability_band.value} | "
            f"{score.conclusion_confidence:.2f} | {score.evidence_coverage:.2f} | "
            f"{score.rubric_coverage:.2f} | {score.assessment_scope.value} |"
        ),
        "",
        "## Core claims",
        "",
        claims.summary,
        "",
        "| Claim | Type | Reported value | Statement | Evidence |",
        "| --- | --- | --- | --- | --- |",
    ]
    if claims.core_claims:
        for claim in claims.core_claims:
            lines.append(
                "| "
                + " | ".join(
                    [
                        _cell(claim.claim_id),
                        _cell(claim.claim_type.value),
                        _cell(claim.reported_value),
                        _cell(claim.statement),
                        _cell(_citations(claim.citations)),
                    ]
                )
                + " |"
            )
    else:
        lines.append("| - | - | - | No core claims were extracted. | - |")

    lines.extend(
        [
            "",
            "## Reported experiment settings",
            "",
            "| Setting | Value | Disclosed | Evidence |",
            "| --- | --- | --- | --- |",
        ]
    )
    if claims.experiment_settings:
        for setting in claims.experiment_settings:
            lines.append(
                "| "
                + " | ".join(
                    [
                        _cell(setting.name),
                        _cell(setting.value),
                        "yes" if setting.disclosed else "no",
                        _cell(_citations(setting.citations)),
                    ]
                )
                + " |"
            )
    else:
        lines.append("| - | - | no | No experiment settings were extracted. |")
    if claims.evidence_quality_notes:
        lines.extend(["", "Evidence quality notes:", *_bullets(claims.evidence_quality_notes)])

    lines.extend(
        [
            "",
            "## Reproduction comparison",
            "",
            comparison.summary,
            "",
            "| Metric | Paper reported | Unit | Paper normalized | Reproduced mean | Scale | Conversion | Std. dev. | "
            "n | Absolute delta | Relative delta | Severity | Status | Evidence |",
            "| --- | ---: | --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | --- | --- | --- |",
        ]
    )
    if comparison.metric_comparisons:
        for metric in comparison.metric_comparisons:
            lines.append(
                "| "
                + " | ".join(
                    [
                        _cell(metric.metric),
                        _number(metric.paper_value),
                        _cell(metric.unit),
                        _number(metric.normalized_paper_value),
                        _number(metric.reproduced_value),
                        _cell(metric.normalized_scale.value),
                        _cell(metric.scale_conversion),
                        _number(metric.reproduced_stddev),
                        _cell(metric.sample_count),
                        _number(metric.absolute_delta),
                        _percent(metric.relative_delta_percent),
                        _cell(metric.severity.value),
                        _cell(metric.computation_status.value),
                        _cell(_citations(metric.citations)),
                    ]
                )
                + " |"
            )
    else:
        lines.append("| - | - | - | - | - | unknown | - | - | - | - | - | unknown | unmatched | - |")
    lines.extend(["", f"**Conclusion stability:** {_inline(comparison.conclusion_stability)}"])

    lines.extend(["", "### Experimental setting differences", ""])
    if comparison.setting_differences:
        lines.extend(
            [
                "| Setting | Paper | Reproduction | Severity | Likely effect | Evidence |",
                "| --- | --- | --- | --- | --- | --- |",
            ]
        )
        for difference in comparison.setting_differences:
            lines.append(
                "| "
                + " | ".join(
                    [
                        _cell(difference.setting),
                        _cell(difference.paper_value),
                        _cell(difference.reproduction_value),
                        _cell(difference.severity.value),
                        _cell(difference.likely_effect),
                        _cell(_citations(difference.citations)),
                    ]
                )
                + " |"
            )
    else:
        lines.append("No setting differences were identified from the supplied evidence.")

    lines.extend(["", "### Deterministic setting checks", ""])
    if comparison.deterministic_setting_checks:
        lines.extend(
            [
                "| Setting | Paper values | Reproduction values | Status | Evidence |",
                "| --- | --- | --- | --- | --- |",
            ]
        )
        for check in comparison.deterministic_setting_checks:
            lines.append(
                "| "
                + " | ".join(
                    [
                        _cell(check.setting),
                        _cell(", ".join(check.paper_values)),
                        _cell(", ".join(check.reproduction_values)),
                        _cell(check.status.value),
                        _cell(_citations([*check.paper_citations, *check.reproduction_citations])),
                    ]
                )
                + " |"
            )
    else:
        lines.append("No supported experiment settings were found on both sides.")
    if comparison.unresolved_questions:
        lines.extend(["", "### Unresolved questions", "", *_bullets(comparison.unresolved_questions)])

    if graph is not None:
        metrics = graph.metrics
        lines.extend(
            [
                "",
                "## Claim-Evidence-Result graph",
                "",
                graph.summary,
                "",
                "| Nodes | Edges | Claim evidence coverage | Contradiction ratio | Orphan claims | "
                "Source closure | Setting coverage | Reproduction support |",
                "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
                (
                    f"| {len(graph.nodes)} | {len(graph.edges)} | {metrics.claim_evidence_coverage:.2f} | "
                    f"{metrics.contradiction_ratio:.2f} | {metrics.orphan_claim_count} | "
                    f"{metrics.source_closure_ratio:.2f} | {metrics.experiment_setting_coverage:.2f} | "
                    f"{metrics.reproduction_support_ratio:.2f} |"
                ),
                "",
                (
                    "Graph relations and coverage metrics are validated locally. Inferred or speculative relations "
                    "do not become deterministic observations merely because they appear in the graph."
                ),
            ]
        )

    lines.extend(
        [
            "",
            "## Reliability rubric",
            "",
            "| Dimension | Weight | Status | Score | Rationale | Evidence gaps | Evidence |",
            "| --- | ---: | --- | ---: | --- | --- | --- |",
        ]
    )
    for dimension in score.dimensions:
        lines.append(
            "| "
            + " | ".join(
                [
                    _cell(dimension.name.value),
                    f"{dimension.weight:.0%}",
                    _cell(dimension.assessment_status.value),
                    _score(dimension.score, suffix=False),
                    _cell(dimension.rationale),
                    _cell("; ".join(dimension.evidence_gaps)),
                    _cell(_citations(dimension.citations)),
                ]
            )
            + " |"
        )

    lines.extend(
        [
            "",
            "## Verdicts",
            "",
            f"**Reproduction:** {score.reproduction_verdict}",
            "",
            f"**Experimental rigor:** {score.experimental_rigor_verdict}",
            "",
            "### Major strengths",
            "",
            *_bullets(score.major_strengths),
            "",
            "### Major risks",
            "",
            *_bullets(score.major_risks),
            "",
            "### Recommended checks",
            "",
            *_bullets(score.recommended_checks),
            "",
            "## Missing reproduction details",
            "",
        ]
    )
    if claims.missing_details:
        for detail in claims.missing_details:
            lines.append(
                f"- **{_inline(detail.item)}** ({detail.severity.value}): {_inline(detail.impact)} "
                f"{_citations(detail.citations)}".rstrip()
            )
    else:
        lines.append("- No missing details were extracted.")

    all_warnings = [*claims.warnings, *comparison.warnings, *score.warnings]
    lines.extend(["", "## Source inventory", ""])
    lines.extend(
        [
            "| Source | Path | Type | SHA-256 |",
            "| --- | --- | --- | --- |",
        ]
    )
    for source in score.sources:
        lines.append(
            "| "
            + " | ".join(
                [
                    _cell(source.source_id),
                    _cell(source.source_path),
                    _cell(source.source_type.value),
                    f"`{source.content_hash}`",
                ]
            )
            + " |"
        )
    if not score.sources:
        lines.append("| - | - | - | No source lineage recorded. |")

    lines.extend(["", "## Audit trail", ""])
    lines.append(
        f"Source runs: `{claims.run_id}`, `{comparison.run_id}`, `{score.run_id}`. "
        "Metric aggregates and the final weighted score are calculated deterministically by ReproScope."
    )
    lines.extend(
        [
            "",
            "### Upstream artifact inventory",
            "",
            "| Role | Run | Path | Type | Schema | File SHA-256 | Payload SHA-256 |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for artifact in artifact_inventory:
        lines.append(
            "| "
            + " | ".join(
                [
                    _cell(artifact.role),
                    _cell(artifact.run_id),
                    _cell(artifact.relative_path),
                    _cell(artifact.artifact_type),
                    _cell(artifact.schema_version),
                    f"`{artifact.content_hash}`",
                    f"`{artifact.payload_hash}`" if artifact.payload_hash else "-",
                ]
            )
            + " |"
        )

    lines.extend(
        [
            "",
            "### Direct parent lineage",
            "",
            "| Child role | Child run | Parent role | Parent run | Parent path | Parent file SHA-256 |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    parent_count = 0
    for artifact in artifact_inventory:
        for parent in artifact.direct_parents:
            parent_count += 1
            lines.append(
                "| "
                + " | ".join(
                    [
                        _cell(artifact.role),
                        _cell(artifact.run_id),
                        _cell(parent.role),
                        _cell(parent.run_id),
                        _cell(parent.relative_path),
                        f"`{parent.content_hash}`",
                    ]
                )
                + " |"
            )
    if parent_count == 0:
        lines.append("| - | - | - | - | - | No direct parent artifacts recorded. |")

    if comparison.group_filters:
        rendered_filters = ", ".join(f"{key}={value}" for key, value in comparison.group_filters.items())
        lines.append(f"Experiment group filters: `{_inline(rendered_filters)}`.")
    if all_warnings:
        lines.extend(["", "Warnings:"])
        for warning in all_warnings:
            lines.append(f"- `{warning.code}`: {_inline(warning.message)}")
    return "\n".join(lines)


def _citations(citations: Iterable[EvidenceCitation]) -> str:
    return ", ".join(f"[{citation.source_id}@{citation.locator}]" for citation in citations) or "-"


def _number(value: float | None) -> str:
    return "-" if value is None else f"{value:.6g}"


def _percent(value: float | None) -> str:
    return "-" if value is None else f"{value:.4g}%"


def _score(value: float | None, *, suffix: bool = True) -> str:
    if value is None:
        return "not assessed"
    rendered = f"{value:.2f}"
    return f"{rendered}/100" if suffix else rendered


def _cell(value: object | None) -> str:
    if value is None or value == "":
        return "-"
    return _inline(str(value))


def _inline(value: str) -> str:
    return value.replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()


def _bullets(items: list[str]) -> list[str]:
    return [f"- {_inline(item)}" for item in items] or ["- None recorded."]
