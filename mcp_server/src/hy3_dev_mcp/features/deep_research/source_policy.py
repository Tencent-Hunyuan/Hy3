"""Source trust and supplemental-source policy for deep research."""

from __future__ import annotations

from hy3_dev_mcp.features.deep_research.schemas import DocumentCandidate, ResearchRequest


def user_confirmed_supplements(request: ResearchRequest) -> list[DocumentCandidate]:
    """Convert explicit user-confirmed supplementary URLs into deferred candidates."""
    return [
        DocumentCandidate(
            url=url,
            source_kind="trusted_technical",
            verification="user_confirmed_supplement",
        )
        for url in request.trusted_supplement_urls
    ]
