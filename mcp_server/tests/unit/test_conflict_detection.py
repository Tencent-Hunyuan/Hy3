from hy3_dev_mcp.features.deep_research.conflict_detection import (
    detect_source_conflicts,
    detect_version_differences,
)
from hy3_dev_mcp.features.deep_research.research_plan import build_research_plan
from hy3_dev_mcp.features.deep_research.schemas import (
    DocumentSection,
    EvidenceSource,
    ResearchRequest,
)


def _source(
    source_id: str,
    *,
    version: str | None,
    source_kind: str = "official_docs",
    text: str,
) -> EvidenceSource:
    return EvidenceSource(
        source_id=source_id,
        title=f"Acme {source_id}",
        url=f"https://docs.acme.example/{source_id}",
        retrieved_at="2026-07-28T00:00:00+00:00",
        version=version,
        updated_at=None,
        verification="user_confirmed_domain",
        source_kind=source_kind,  # type: ignore[arg-type]
        sections=(DocumentSection(heading="Timeout", anchor="timeout", text=text),),
    )


def test_different_document_versions_are_not_reported_as_source_conflicts() -> None:
    plan = build_research_plan(
        ResearchRequest(
            question="Compare timeout support between versions.",
            technology="Acme SDK",
            version="2.4.0",
        )
    )
    sources = (
        _source("old", version="2.4.0", text="Timeout is supported."),
        _source("current", version="3.0.0", text="Timeout is supported."),
    )

    assert detect_source_conflicts(sources, plan) == ()
    differences = detect_version_differences(sources)
    assert differences[0].versions == ("2.4.0", "3.0.0")


def test_opposite_explicit_statements_are_reported_as_a_conflict() -> None:
    plan = build_research_plan(
        ResearchRequest(
            question="Does Acme SDK support timeout?",
            technology="Acme SDK",
        )
    )
    sources = (
        _source("supports", version=None, text="The SDK supports timeout configuration."),
        _source(
            "does-not-support",
            version=None,
            text="The SDK does not support timeout configuration.",
        ),
    )

    conflicts = detect_source_conflicts(sources, plan)

    assert len(conflicts) == 1
    assert conflicts[0].kind == "statement"
    assert conflicts[0].source_ids == ("does-not-support", "supports")


def test_inconsistent_current_stable_release_declarations_are_reported() -> None:
    plan = build_research_plan(
        ResearchRequest(question="What is the current stable release?", technology="Acme")
    )
    sources = (
        _source(
            "release-1",
            version=None,
            source_kind="release_notes",
            text="The current stable release is v3.0.0.",
        ),
        _source(
            "release-2",
            version=None,
            source_kind="release_notes",
            text="The current stable release is v4.0.0.",
        ),
    )

    conflicts = detect_source_conflicts(sources, plan)

    assert len(conflicts) == 1
    assert conflicts[0].kind == "stable_version"
