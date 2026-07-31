"""Conservative deterministic conflict detection for fetched evidence."""

from __future__ import annotations

import re

from hy3_dev_mcp.features.deep_research.research_plan import ResearchPlan
from hy3_dev_mcp.features.deep_research.schemas import (
    EvidenceSource,
    SourceConflict,
    VersionDifference,
)
from hy3_dev_mcp.features.deep_research.stable_version import (
    declared_stable_version,
)

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?。！？])\s*")
_TOKEN_PATTERN = re.compile(r"[A-Za-z][A-Za-z0-9_./:-]{1,}")
_NEGATIVE_MARKERS = (
    "does not support",
    "not supported",
    "unsupported",
    "disabled",
    "not available",
    "deprecated",
    "不支持",
    "不可用",
    "禁用",
    "禁止",
    "已废弃",
)
_POSITIVE_MARKERS = (
    "supports",
    "supported",
    "enabled",
    "available",
    "支持",
    "可用",
    "允许",
    "启用",
)
_STOP_WORDS = {
    "and",
    "current",
    "does",
    "latest",
    "not",
    "official",
    "release",
    "stable",
    "supports",
    "support",
    "the",
    "this",
    "version",
    "with",
}


def detect_source_conflicts(
    sources: tuple[EvidenceSource, ...],
    plan: ResearchPlan,
) -> tuple[SourceConflict, ...]:
    """Return only explicit disagreements, never ordinary version differences."""
    return (
        *_stable_version_conflicts(sources),
        *_statement_conflicts(sources, plan),
    )


def _stable_version_conflicts(
    sources: tuple[EvidenceSource, ...],
) -> tuple[SourceConflict, ...]:
    declarations: dict[str, list[str]] = {}
    for source in sources:
        if source.source_kind != "release_notes":
            continue
        declared = declared_stable_version(
            "\n".join(
                f"{section.heading}\n{section.text}" for section in source.sections
            )
        )
        if declared:
            declarations.setdefault(declared, []).append(source.source_id)
    if len(declarations) < 2:
        return ()

    details = "；".join(
        f"{version}: {', '.join(source_ids)}"
        for version, source_ids in sorted(declarations.items())
    )
    return (
        SourceConflict(
            kind="stable_version",
            source_ids=tuple(
                source_id
                for source_ids in declarations.values()
                for source_id in source_ids
            ),
            details=f"多个发布说明均声明为当前稳定版本，但版本不一致：{details}。",
        ),
    )


def detect_version_differences(
    sources: tuple[EvidenceSource, ...],
) -> tuple[VersionDifference, ...]:
    """Report distinct page versions as observations rather than source conflicts."""
    versions: dict[str, list[str]] = {}
    for source in sources:
        if source.version:
            versions.setdefault(source.version, []).append(source.source_id)
    if len(versions) < 2:
        return ()

    return (
        VersionDifference(
            versions=tuple(sorted(versions)),
            source_ids=tuple(
                source_id
                for source_ids in versions.values()
                for source_id in source_ids
            ),
        ),
    )


def _statement_conflicts(
    sources: tuple[EvidenceSource, ...],
    plan: ResearchPlan,
) -> tuple[SourceConflict, ...]:
    statements = [
        statement
        for source in sources
        for section in source.sections
        for statement in _polarity_statements(
            source.source_id,
            section.text,
            plan.target_terms,
        )
    ]
    conflicts: list[SourceConflict] = []
    seen: set[tuple[str, str]] = set()
    for left_index, left in enumerate(statements):
        for right in statements[left_index + 1 :]:
            if left[0] == right[0] or left[1] == right[1]:
                continue
            shared_terms = left[3] & right[3]
            if not shared_terms:
                continue
            key = tuple(sorted((left[0], right[0])))
            if key in seen:
                continue
            seen.add(key)
            conflicts.append(
                SourceConflict(
                    kind="statement",
                    source_ids=key,
                    details=(
                        "不同来源对相同主题给出了相反表述："
                        f"{', '.join(sorted(shared_terms))}。"
                    ),
                    evidence_quotes=(left[2], right[2]),
                )
            )
    return tuple(conflicts)


def _polarity_statements(
    source_id: str,
    text: str,
    target_terms: tuple[str, ...],
) -> tuple[tuple[str, int, str, set[str]], ...]:
    statements: list[tuple[str, int, str, set[str]]] = []
    for sentence in _SENTENCE_SPLIT.split(text):
        value = sentence.strip()
        lowered = value.lower()
        if not value or not _matches_target(lowered, target_terms):
            continue
        polarity = _polarity(lowered)
        if polarity is None:
            continue
        terms = {
            term
            for term in target_terms
            if term in lowered and term not in _STOP_WORDS
        }
        if not terms:
            terms = {
                token
                for token in _TOKEN_PATTERN.findall(lowered)
                if token not in _STOP_WORDS
            }
        statements.append((source_id, polarity, value, terms))
    return tuple(statements)


def _matches_target(text: str, target_terms: tuple[str, ...]) -> bool:
    return not target_terms or any(term in text for term in target_terms)


def _polarity(text: str) -> int | None:
    if any(marker in text for marker in _NEGATIVE_MARKERS):
        return -1
    if any(marker in text for marker in _POSITIVE_MARKERS):
        return 1
    return None
