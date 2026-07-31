"""Data models for the deep research tool."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal
from urllib.parse import urlparse

SourceVerification = Literal[
    "user_confirmed_url",
    "user_confirmed_domain",
    "user_confirmed_supplement",
    "same_domain_as_confirmed_url",
    "auto_discovered",
]
SourceKind = Literal[
    "official_docs",
    "release_notes",
    "api_reference",
    "official_announcement",
    "trusted_technical",
    "candidate",
]


class ResearchInputError(ValueError):
    """Raised when a deep research request is invalid."""


@dataclass(frozen=True)
class ResearchRequest:
    question: str
    technology: str = ""
    version: str | None = None
    official_docs_url: str | None = None
    official_domain: str | None = None
    trusted_supplement_urls: tuple[str, ...] = ()
    max_sources: int = 3

    def __post_init__(self) -> None:
        if not self.question.strip():
            raise ResearchInputError("question must not be empty.")
        if not 1 <= self.max_sources <= 5:
            raise ResearchInputError("max_sources must be between 1 and 5.")
        if self.official_docs_url:
            _validated_document_url(self.official_docs_url, "official_docs_url")
        if self.official_docs_url and self.official_domain:
            expected_domain = _validated_domain(self.official_domain)
            url_domain = (urlparse(self.official_docs_url).hostname or "").lower()
            if not (
                url_domain == expected_domain
                or url_domain.endswith(f".{expected_domain}")
            ):
                raise ResearchInputError(
                    "official_docs_url must belong to official_domain when both are provided."
                )
        elif self.official_domain:
            _validated_domain(self.official_domain)
        if len(self.trusted_supplement_urls) > 3:
            raise ResearchInputError(
                "trusted_supplement_urls can contain at most three user-confirmed URLs."
            )
        for url in self.trusted_supplement_urls:
            _validated_document_url(url, "trusted_supplement_urls")


@dataclass(frozen=True)
class DocumentCandidate:
    url: str
    source_kind: SourceKind
    verification: SourceVerification


@dataclass(frozen=True)
class DocumentSection:
    heading: str
    anchor: str | None
    text: str


@dataclass(frozen=True)
class DocumentPage:
    url: str
    title: str
    version: str | None
    updated_at: str | None
    sections: tuple[DocumentSection, ...]
    verification: SourceVerification
    source_kind: SourceKind


@dataclass(frozen=True)
class EvidenceSource:
    source_id: str
    title: str
    url: str
    retrieved_at: str
    version: str | None
    updated_at: str | None
    verification: SourceVerification
    source_kind: SourceKind
    sections: tuple[DocumentSection, ...]

    def to_prompt_payload(self) -> dict[str, object]:
        return {
            "source_id": self.source_id,
            "title": self.title,
            "url": self.url,
            "retrieved_at": self.retrieved_at,
            "version": self.version,
            "updated_at": self.updated_at,
            "verification": self.verification,
            "source_kind": self.source_kind,
            "sections": [
                {
                    "heading": section.heading,
                    "anchor": section.anchor,
                    "text": section.text,
                }
                for section in self.sections
            ],
        }


@dataclass(frozen=True)
class StableVersionEvidence:
    version: str
    source_id: str
    title: str
    url: str
    updated_at: str | None
    verification: SourceVerification
    confirmation: str

    def to_dict(self) -> dict[str, str | None]:
        return {
            "version": self.version,
            "source_id": self.source_id,
            "title": self.title,
            "url": self.url,
            "updated_at": self.updated_at,
            "verification": self.verification,
            "confirmation": self.confirmation,
        }


@dataclass(frozen=True)
class ResearchFinding:
    claim: str
    classification: Literal["fact", "inference", "version_difference"]
    source_ids: tuple[str, ...]
    section_anchors: tuple[str, ...] = ()
    evidence_quotes: tuple[str, ...] = ()


@dataclass(frozen=True)
class ResearchSynthesis:
    summary: str
    version_basis: str
    key_findings: tuple[ResearchFinding, ...]
    uncertainties: tuple[str, ...]
    next_steps: tuple[str, ...]
    summary_evidence_quotes: tuple[str, ...] = ()
    version_basis_evidence_quotes: tuple[str, ...] = ()


@dataclass(frozen=True)
class SourceConflict:
    """A conservative, programmatically detected disagreement in the evidence."""

    kind: Literal["statement", "stable_version"]
    source_ids: tuple[str, ...]
    details: str
    evidence_quotes: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": self.kind,
            "source_ids": list(self.source_ids),
            "details": self.details,
            "evidence_quotes": list(self.evidence_quotes),
        }


@dataclass(frozen=True)
class VersionDifference:
    """A factual observation that sources describe different document versions."""

    versions: tuple[str, ...]
    source_ids: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "versions": list(self.versions),
            "source_ids": list(self.source_ids),
        }


@dataclass(frozen=True)
class ResearchReport:
    question: str
    technology: str
    requested_version: str | None
    research_plan: dict[str, object]
    version_assumption: str
    stable_version_evidence: StableVersionEvidence | None
    summary: str
    summary_evidence_quotes: tuple[str, ...]
    version_basis_evidence_quotes: tuple[str, ...]
    key_findings: tuple[ResearchFinding, ...]
    sources: tuple[EvidenceSource, ...]
    uncertainties: tuple[str, ...]
    version_differences: tuple[VersionDifference, ...]
    conflicts: tuple[SourceConflict, ...]
    next_steps: tuple[str, ...]
    warnings: tuple[str, ...] = field(default_factory=tuple)
    status: Literal["success", "insufficient_evidence"] = "success"
    research_stats: dict[str, object] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        source_lookup = {source.source_id: source for source in self.sources}
        findings = [
            {
                "claim": finding.claim,
                "classification": finding.classification,
                "sources": [
                    {
                        "source_id": source_id,
                        "title": source_lookup[source_id].title,
                        "url": source_lookup[source_id].url,
                    }
                    for source_id in finding.source_ids
                    if source_id in source_lookup
                ],
                "section_anchors": list(finding.section_anchors),
                "evidence_quotes": list(finding.evidence_quotes),
            }
            for finding in self.key_findings
        ]
        sources = [
            {
                "source_id": source.source_id,
                "title": source.title,
                "url": source.url,
                "retrieved_at": source.retrieved_at,
                "version": source.version,
                "updated_at": source.updated_at,
                "verification": source.verification,
                "source_kind": source.source_kind,
                "sections": [
                    {
                        "heading": section.heading,
                        "anchor": section.anchor,
                    }
                    for section in source.sections
                ],
            }
            for source in self.sources
        ]
        return {
            "status": self.status,
            "question": self.question,
            "technology": self.technology,
            "requested_version": self.requested_version,
            "research_plan": self.research_plan,
            "version_assumption": self.version_assumption,
            "stable_version_evidence": (
                self.stable_version_evidence.to_dict()
                if self.stable_version_evidence
                else None
            ),
            "summary": self.summary,
            "summary_evidence_quotes": list(self.summary_evidence_quotes),
            "version_basis_evidence_quotes": list(
                self.version_basis_evidence_quotes
            ),
            "key_findings": findings,
            "sources": sources,
            "uncertainties": list(self.uncertainties),
            "version_differences": [
                difference.to_dict() for difference in self.version_differences
            ],
            "conflicts": [conflict.to_dict() for conflict in self.conflicts],
            "next_steps": list(self.next_steps),
            "warnings": list(self.warnings),
            "research_stats": dict(self.research_stats),
        }
def _validated_domain(value: str) -> str:
    parsed = urlparse(value if "://" in value else f"https://{value}")
    hostname = (parsed.hostname or "").lower()
    if not hostname or any(character.isspace() for character in hostname):
        raise ResearchInputError(
            "official_domain must contain a valid domain name or HTTPS URL."
        )
    return hostname


def _validated_document_url(value: str, field_name: str) -> None:
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ResearchInputError(
            f"{field_name} must contain complete HTTP or HTTPS URLs."
        )
    if parsed.username is not None or parsed.password is not None:
        raise ResearchInputError(
            f"{field_name} must not contain embedded credentials."
        )
