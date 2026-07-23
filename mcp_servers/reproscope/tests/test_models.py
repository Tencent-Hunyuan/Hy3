from __future__ import annotations

import pytest
from pydantic import ValidationError

from hy3_reproscope_mcp.models import (
    EvidenceItem,
    EvidenceKind,
    MetricComparison,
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

    derived = EvidenceItem(
        statement="Python recalculated the aggregate.",
        kind=EvidenceKind.DETERMINISTICALLY_DERIVED,
        source_references=[reference],
    )
    assert derived.kind.value == "deterministically_derived"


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


def test_reliability_dimension_can_be_explicitly_unassessed() -> None:
    result = ReliabilityScoreResult.model_validate(
        {
            "run_id": "score_test",
            "overall_score": None,
            "reliability_band": "insufficient",
            "conclusion_confidence": 0.2,
            "summary": "The evidence is insufficient.",
            "dimensions": [
                {
                    "name": "reproduction_result_agreement",
                    "score": None,
                    "assessment_status": "insufficient_evidence",
                    "rationale": "No independent reproduction was supplied.",
                }
            ],
            "reproduction_verdict": "Not assessed.",
            "experimental_rigor_verdict": "Not assessed.",
        }
    )

    assert result.overall_score is None
    assert result.dimensions[0].score is None
    assert result.dimensions[0].assessment_status.value == "insufficient_evidence"


def test_strict_models_reject_non_finite_values() -> None:
    with pytest.raises(ValidationError):
        MetricComparison(
            metric="accuracy",
            paper_value=float("nan"),
            severity="unknown",
            conclusion="The value is invalid.",
        )
