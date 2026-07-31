"""Stable-version evidence extraction for trusted release documentation."""

from __future__ import annotations

import re
from dataclasses import dataclass

from hy3_dev_mcp.features.deep_research.schemas import EvidenceSource

_VERSION = r"([0-9]+(?:\.[0-9]+){0,3}(?:[-+][A-Za-z0-9.-]+)?)"
_CURRENT_STABLE_PATTERNS = (
    re.compile(
        rf"\b(?:current|latest)\s+(?:stable\s+)?(?:release|version)\s*"
        rf"(?:is|:|-)?\s*v?{_VERSION}\b",
        re.IGNORECASE,
    ),
    re.compile(
        rf"\bv?{_VERSION}\s*(?:\(|-|:)?\s*(?:latest|current|stable)\b",
        re.IGNORECASE,
    ),
    re.compile(
        rf"(?:当前|最新)(?:稳定)?(?:版本|版|发布版)?\s*(?:为|是|:|：|-)?\s*v?{_VERSION}",
        re.IGNORECASE,
    ),
    re.compile(
        rf"v?{_VERSION}\s*(?:\(|（|-|：|:)?\s*(?:最新|当前|稳定)(?:版本|版)?",
        re.IGNORECASE,
    ),
)
_PRERELEASE = re.compile(r"(?:alpha|beta|preview|rc|dev|nightly)", re.IGNORECASE)


@dataclass(frozen=True)
class ResolvedStableVersion:
    version: str
    source_id: str
    confirmation: str


def resolve_stable_version(
    sources: tuple[EvidenceSource, ...],
) -> ResolvedStableVersion | None:
    """Return a stable version only when trusted release text explicitly declares it."""
    for source in sources:
        if source.source_kind != "release_notes":
            continue
        for section in source.sections:
            version = declared_stable_version(
                f"{section.heading}\n{section.text}"
            )
            if version:
                return ResolvedStableVersion(
                    version=version,
                    source_id=source.source_id,
                    confirmation="可信发布说明正文明确声明为当前稳定版本。",
                )
    return None


def declared_stable_version(text: str) -> str | None:
    """Extract an explicitly declared current stable version from release text."""
    for pattern in _CURRENT_STABLE_PATTERNS:
        match = pattern.search(text)
        if match and not _PRERELEASE.search(match.group(1)):
            return match.group(1)
    return None
