from __future__ import annotations

import pytest
from pydantic import ValidationError

from hy3_reproscope_mcp.models import (
    EvidenceItem,
    EvidenceKind,
    ReliabilityScoreResult,
    SourceReference,
    SourceType,
)


def test_source_reference_requires_sha256_and_one_based_locations() -> None:
    reference = SourceReference(
        source_id="paper-1",
        source_path="paper.md",
        source_type=SourceType.MARKDOWN,
        content_hash="a" * 64,
        line_start=1,
        line_end=2,
        excerpt="Evidence text",
    )

    evidence = EvidenceItem(
        statement="The paper reports the metric.",
        kind=EvidenceKind.OBSERVED,
        source_references=[reference],
    )

    assert evidence.source_references[0].content_hash == "a" * 64


def test_source_reference_rejects_invalid_hash() -> None:
    with pytest.raises(ValidationError):
        SourceReference(
            source_id="paper-1",
            source_path="paper.md",
            source_type=SourceType.MARKDOWN,
            content_hash="not-a-sha256",
        )


def test_reliability_score_rejects_out_of_range_dimension() -> None:
    with pytest.raises(ValidationError):
        ReliabilityScoreResult.model_validate(
            {
                "run_id": "score_test",
                "overall_score": 90,
                "reliability_band": "strong",
                "conclusion_confidence": 0.8,
                "summary": "Summary",
                "dimensions": [
                    {
                        "name": "baseline_fairness",
                        "score": 101,
                        "weight": 1,
                        "rationale": "Out of range",
                    }
                ],
                "reproduction_verdict": "Supported",
                "experimental_rigor_verdict": "Strong",
            }
        )
