"""Artifact lineage checks based on immutable source content hashes."""

from __future__ import annotations

from collections.abc import Iterable

from .errors import ArtifactLineageError
from .models import (
    BuildEvidenceGraphResult,
    CompareReproductionResult,
    ExtractClaimsResult,
    ReliabilityScoreResult,
    SourceReference,
)


def validate_score_context(
    *,
    paper_sources: list[SourceReference],
    reproduction_sources: list[SourceReference],
    claims: ExtractClaimsResult | None,
    comparison: CompareReproductionResult | None,
) -> None:
    """Ensure optional prior artifacts describe the currently loaded source bytes."""

    if claims is not None:
        _require_role_match("claim artifact", claims.sources, paper_sources, "paper")
    if comparison is not None:
        if not reproduction_sources:
            raise ArtifactLineageError(
                "A comparison artifact requires matching reproduction_paths when scoring.",
                hint="Pass the original reproduction files or omit comparison_artifact_path.",
            )
        _require_role_match("comparison artifact", comparison.sources, paper_sources, "paper")
        _require_role_match("comparison artifact", comparison.sources, reproduction_sources, "repro")


def validate_report_lineage(
    claims: ExtractClaimsResult,
    comparison: CompareReproductionResult,
    score: ReliabilityScoreResult,
) -> None:
    """Reject reports assembled from unrelated or stale analysis artifacts."""

    _require_role_match("comparison artifact", comparison.sources, claims.sources, "paper")
    _require_role_match("score artifact", score.sources, claims.sources, "paper")
    _require_role_match("score artifact", score.sources, comparison.sources, "repro")


def validate_graph_artifact_lineage(
    graph: BuildEvidenceGraphResult,
    claims: ExtractClaimsResult,
    comparison: CompareReproductionResult,
    score: ReliabilityScoreResult,
) -> None:
    """Ensure a graph was built from the exact artifacts supplied to report rendering."""

    expected_run_ids = [claims.run_id, comparison.run_id, score.run_id]
    if graph.source_run_ids != expected_run_ids:
        raise ArtifactLineageError(
            "The evidence graph was not built from the supplied analysis artifacts.",
            hint="Rebuild the evidence graph from the current claim, comparison, and score artifacts.",
        )
    _require_role_match("evidence graph artifact", graph.sources, claims.sources, "paper")
    _require_role_match("evidence graph artifact", graph.sources, comparison.sources, "repro")


def merge_sources(*groups: Iterable[SourceReference]) -> list[SourceReference]:
    """Merge source inventories while preserving first-seen order."""

    merged: list[SourceReference] = []
    seen: set[tuple[str, str]] = set()
    for group in groups:
        for source in group:
            key = (source.source_id, source.content_hash)
            if key not in seen:
                seen.add(key)
                merged.append(source)
    return merged


def _require_role_match(
    artifact_label: str,
    actual: list[SourceReference],
    expected: list[SourceReference],
    role: str,
) -> None:
    actual_hashes = _role_hashes(actual, role)
    expected_hashes = _role_hashes(expected, role)
    if not actual_hashes:
        raise ArtifactLineageError(
            f"The {artifact_label} has no {role} source lineage.",
            hint="Re-run the upstream tool with the current ReproScope version.",
        )
    if actual_hashes != expected_hashes:
        raise ArtifactLineageError(
            f"The {artifact_label} does not match the current {role} source content.",
            hint="Use artifacts generated from exactly the same input files, or re-run the upstream tools.",
        )


def _role_hashes(sources: Iterable[SourceReference], role: str) -> tuple[tuple[str, str], ...]:
    prefix = f"{role}_"
    return tuple(
        sorted((source.source_id, source.content_hash) for source in sources if source.source_id.startswith(prefix))
    )
