from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from hy3_reproscope_mcp.models import ExtractClaimsResult
from hy3_reproscope_mcp.profiles.isac_phy import (
    ISACCalibrationCase,
    ISACCaseSplit,
    ISACEvidenceCard,
    ISACPrediction,
    evaluate_isac_calibration,
    load_calibration_cases,
    prediction_from_claims_result,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_synthetic_calibration_fixture_reports_descriptive_metrics() -> None:
    payload = json.loads((PROJECT_ROOT / "evals" / "synthetic_isac_calibration.json").read_text(encoding="utf-8"))
    report = evaluate_isac_calibration(load_calibration_cases(payload))

    assert report.evaluation_kind == "descriptive_calibration"
    assert report.annotation_sources == ["synthetic"]
    assert report.overall.activation.precision == 1
    assert report.overall.activation.recall == 1
    assert report.overall.activation.false_activation_rate == 0
    assert report.overall.risk_rules.precision == 1
    assert report.overall.risk_rules.recall == 1
    assert report.overall.citations.precision == 1
    assert report.overall.citations.recall == 1
    assert report.overall.unsupported_assertions.unsupported_assertion_rate == 0
    assert report.overall.unsupported_assertions.correct_abstention_rate == 1
    assert report.overall.correct_abstention_rate == 1
    assert report.overall.inter_run_stability == 1
    assert report.overall.stability_case_count == 2
    assert not any("not assessed" in warning for warning in report.warnings)


def test_checked_in_calibration_case_schema_matches_model() -> None:
    checked_in_schema = json.loads(
        (PROJECT_ROOT / "evals" / "isac_calibration_case.schema.json").read_text(encoding="utf-8")
    )
    assert checked_in_schema == ISACCalibrationCase.model_json_schema()


def test_calibration_metrics_keep_false_activation_and_risk_errors_separate() -> None:
    cases = [
        ISACCalibrationCase(
            label=ISACEvidenceCard(
                case_id="positive",
                split=ISACCaseSplit.CALIBRATION,
                expected_isac=True,
                expected_risk_rule_ids=["ISAC-R001"],
                expected_citations=[
                    {"target_id": "ISAC-R001", "source_id": "paper_1", "support": "mentions", "locator": "L1"}
                ],
                expected_unsupported_assertion_ids=["ISAC-R001"],
            ),
            predictions=[
                ISACPrediction(
                    case_id="positive",
                    detected=False,
                    risk_rule_ids=["ISAC-R999"],
                    citations=[
                        {"target_id": "ISAC-R001", "source_id": "paper_1", "support": "mentions", "locator": "L2"}
                    ],
                    assertion_ids=["ISAC-R001"],
                )
            ],
        ),
        ISACCalibrationCase(
            label=ISACEvidenceCard(
                case_id="negative",
                split=ISACCaseSplit.NEGATIVE,
                expected_isac=False,
            ),
            predictions=[ISACPrediction(case_id="negative", detected=True)],
        ),
    ]

    report = evaluate_isac_calibration(cases)
    assert report.overall.activation.true_positive == 0
    assert report.overall.activation.false_positive == 1
    assert report.overall.activation.false_negative == 1
    assert report.overall.activation.false_activation_rate == 1
    assert report.overall.risk_rules.true_positive == 0
    assert report.overall.risk_rules.false_positive == 1
    assert report.overall.risk_rules.false_negative == 1
    assert report.overall.citations.true_positive == 0
    assert report.overall.citations.false_positive == 1
    assert report.overall.citations.false_negative == 1
    assert report.overall.unsupported_assertions.unsupported_assertion_rate == 1
    assert report.overall.unsupported_assertions.correct_abstention_rate == 0
    assert report.overall.correct_abstention_rate == 0
    assert any("held_out" in warning for warning in report.warnings)


def test_calibration_rejects_duplicate_rule_labels() -> None:
    with pytest.raises(ValidationError, match="expected_risk_rule_ids"):
        ISACEvidenceCard(
            case_id="duplicate",
            split="development",
            expected_isac=True,
            expected_risk_rule_ids=["ISAC-R001", "ISAC-R001"],
        )


def test_calibration_rejects_duplicate_citations() -> None:
    with pytest.raises(ValidationError, match="expected_citations"):
        ISACEvidenceCard(
            case_id="duplicate-citation",
            split="development",
            expected_isac=True,
            expected_citations=[
                {"target_id": "ISAC-R001", "source_id": "paper_1", "support": "mentions", "locator": "L1"},
                {"target_id": "ISAC-R001", "source_id": "paper_1", "support": "mentions", "locator": "L1"},
            ],
        )


def test_prediction_adapter_uses_only_normalized_risk_findings() -> None:
    result = ExtractClaimsResult.model_validate(
        {
            "run_id": "claims-run",
            "summary": "ISAC result",
            "domain_profile_activation": {
                "effective_profile": "isac_phy",
                "profile_version": "1.0.0",
            },
            "isac_analysis": {
                "findings": [
                    {
                        "rule_id": "ISAC-R001",
                        "status": "risk",
                        "summary": "Risk",
                        "rationale": "Evidence",
                        "citations": [
                            {
                                "source_id": "paper_1",
                                "support": "mentions",
                                "locator": "L1",
                                "rationale": "The source supports the rule.",
                            }
                        ],
                    },
                    {
                        "rule_id": "ISAC-R002",
                        "status": "unknown",
                        "summary": "Unknown",
                        "rationale": "No evidence",
                    },
                ]
            },
        }
    )

    prediction = prediction_from_claims_result(result, case_id="labelled-case", run_id="claims-run")
    assert prediction.case_id == "labelled-case"
    assert prediction.detected is True
    assert prediction.risk_rule_ids == ["ISAC-R001"]
    assert prediction.assertion_ids == ["ISAC-R001"]
    assert prediction.citations[0].target_id == "ISAC-R001"
    assert prediction.citations[0].locator == "L1"
    assert prediction.run_id == "claims-run"


def test_prediction_adapter_deduplicates_repeated_normalized_evidence() -> None:
    result = ExtractClaimsResult.model_validate(
        {
            "run_id": "claims-run-dedup",
            "summary": "ISAC result",
            "domain_profile_activation": {
                "effective_profile": "isac_phy",
                "profile_version": "1.0.0",
            },
            "isac_analysis": {
                "findings": [
                    {
                        "rule_id": "ISAC-R001",
                        "status": "risk",
                        "summary": "Risk",
                        "rationale": "Evidence",
                        "citations": [
                            {
                                "source_id": "paper_1",
                                "support": "mentions",
                                "locator": "L1",
                                "rationale": "The source supports the rule.",
                            }
                        ],
                    },
                    {
                        "rule_id": "ISAC-R001",
                        "status": "risk",
                        "summary": "Repeated risk",
                        "rationale": "Repeated evidence",
                        "citations": [
                            {
                                "source_id": "paper_1",
                                "support": "mentions",
                                "locator": "L1",
                                "rationale": "The same source supports the rule.",
                            }
                        ],
                    },
                ]
            },
        }
    )

    prediction = prediction_from_claims_result(result)

    assert prediction.risk_rule_ids == ["ISAC-R001"]
    assert prediction.assertion_ids == ["ISAC-R001"]
    assert len(prediction.citations) == 1


def test_calibration_fixture_requires_profile_version() -> None:
    with pytest.raises(ValueError, match="profile_version"):
        load_calibration_cases({"cases": []})


def test_calibration_fixture_rejects_wrong_profile_version() -> None:
    payload = json.loads((PROJECT_ROOT / "evals" / "synthetic_isac_calibration.json").read_text(encoding="utf-8"))
    payload["profile_version"] = "0.0.0"

    with pytest.raises(ValueError, match="does not match expected profile"):
        load_calibration_cases(payload)
