from hy3_dev_mcp.features.deep_research.schemas import (
    DocumentSection,
    EvidenceSource,
)
from hy3_dev_mcp.features.deep_research.stable_version import (
    resolve_stable_version,
)


def _release_source(text: str) -> EvidenceSource:
    return EvidenceSource(
        source_id="source-1",
        title="Acme SDK releases",
        url="https://docs.acme.example/releases",
        retrieved_at="2026-07-28T00:00:00+00:00",
        version=None,
        updated_at="2026-07-28",
        verification="user_confirmed_domain",
        source_kind="release_notes",
        sections=(
            DocumentSection(
                heading="Latest release",
                anchor="latest",
                text=text,
            ),
        ),
    )


def test_stable_version_requires_an_explicit_release_declaration() -> None:
    resolved = resolve_stable_version(
        (_release_source("Version 3.2.1 includes timeout improvements."),)
    )

    assert resolved is None


def test_stable_version_rejects_prerelease_declarations() -> None:
    resolved = resolve_stable_version(
        (_release_source("The current stable release is v4.0.0-rc.1."),)
    )

    assert resolved is None


def test_stable_version_accepts_explicit_stable_release_declaration() -> None:
    resolved = resolve_stable_version(
        (_release_source("The current stable release is v3.2.1."),)
    )

    assert resolved is not None
    assert resolved.version == "3.2.1"


def test_stable_version_accepts_latest_version_heading() -> None:
    resolved = resolve_stable_version(
        (_release_source("v3.2.1 - latest release"),)
    )

    assert resolved is not None
    assert resolved.version == "3.2.1"


def test_stable_version_rejects_an_unrelated_latest_reference() -> None:
    resolved = resolve_stable_version(
        (
            _release_source(
                "Version 3.2.1 improves the latest timeout configuration example."
            ),
        )
    )

    assert resolved is None
