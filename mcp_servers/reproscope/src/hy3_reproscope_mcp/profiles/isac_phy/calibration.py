"""Explicitly labelled, offline calibration helpers for the ISAC profile.

The calibration layer is deliberately separate from MCP Tool execution. It evaluates
already recorded predictions against an Evidence Card and never changes a Tool result,
the generic reliability score, or the profile activation threshold.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ...models import DomainFindingStatus, DomainProfileName, EvidenceCitation, EvidenceSupport, ExtractClaimsResult
from .constants import ISAC_PROFILE_VERSION


class ISACCaseSplit(StrEnum):
    """Evaluation split used for an ISAC Evidence Card."""

    DEVELOPMENT = "development"
    CALIBRATION = "calibration"
    HELD_OUT = "held_out"
    NEGATIVE = "negative"
    DEMO = "demo"


class ISACCitation(BaseModel):
    """The auditable part of one citation label or prediction."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    target_id: str = Field(min_length=1)
    source_id: str = Field(min_length=1)
    support: EvidenceSupport
    locator: str = Field(min_length=1, max_length=200)


class ISACEvidenceCard(BaseModel):
    """Human-provided ground truth for one bounded ISAC case."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    case_id: str = Field(min_length=1)
    split: ISACCaseSplit
    expected_isac: bool
    expected_risk_rule_ids: list[str] = Field(default_factory=list)
    expected_citations: list[ISACCitation] = Field(default_factory=list)
    expected_unsupported_assertion_ids: list[str] = Field(default_factory=list)
    expected_abstention: bool | None = None
    annotation_source: Literal["expert", "reviewed", "synthetic"] = "synthetic"
    notes: str | None = None

    @model_validator(mode="after")
    def validate_labels(self) -> ISACEvidenceCard:
        if len(set(self.expected_risk_rule_ids)) != len(self.expected_risk_rule_ids):
            raise ValueError("expected_risk_rule_ids must be unique")
        for rule_id in self.expected_risk_rule_ids:
            if not _is_rule_id(rule_id):
                raise ValueError(f"expected_risk_rule_ids contains an invalid rule ID: {rule_id}")
        _validate_unique_citations(self.expected_citations, field_name="expected_citations")
        _validate_unique_strings(
            self.expected_unsupported_assertion_ids,
            field_name="expected_unsupported_assertion_ids",
        )
        if self.expected_abstention is None:
            self.expected_abstention = not self.expected_isac
        return self


class ISACPrediction(BaseModel):
    """One recorded detector/profile prediction for an Evidence Card."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    case_id: str = Field(min_length=1)
    detected: bool
    risk_rule_ids: list[str] = Field(default_factory=list)
    citations: list[ISACCitation] = Field(default_factory=list)
    assertion_ids: list[str] = Field(default_factory=list)
    run_id: str | None = None

    @model_validator(mode="after")
    def validate_prediction(self) -> ISACPrediction:
        if len(set(self.risk_rule_ids)) != len(self.risk_rule_ids):
            raise ValueError("risk_rule_ids must be unique")
        for rule_id in self.risk_rule_ids:
            if not _is_rule_id(rule_id):
                raise ValueError(f"risk_rule_ids contains an invalid rule ID: {rule_id}")
        _validate_unique_citations(self.citations, field_name="citations")
        _validate_unique_strings(self.assertion_ids, field_name="assertion_ids")
        return self


class ISACCalibrationCase(BaseModel):
    """A labelled case plus one or more predictions for stability checks."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    label: ISACEvidenceCard
    predictions: list[ISACPrediction] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_case_ids(self) -> ISACCalibrationCase:
        if any(prediction.case_id != self.label.case_id for prediction in self.predictions):
            raise ValueError("all prediction case_id values must match the Evidence Card")
        return self


class ISACBinaryMetrics(BaseModel):
    """Confusion counts and derived metrics for profile activation."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    case_count: int = Field(ge=0)
    true_positive: int = Field(ge=0)
    false_positive: int = Field(ge=0)
    true_negative: int = Field(ge=0)
    false_negative: int = Field(ge=0)
    precision: float | None = Field(default=None, ge=0, le=1)
    recall: float | None = Field(default=None, ge=0, le=1)
    f1: float | None = Field(default=None, ge=0, le=1)
    false_activation_rate: float | None = Field(default=None, ge=0, le=1)


class ISACSetMetrics(BaseModel):
    """Set-level precision/recall for risk-rule predictions."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    expected_count: int = Field(ge=0)
    predicted_count: int = Field(ge=0)
    true_positive: int = Field(ge=0)
    false_positive: int = Field(ge=0)
    false_negative: int = Field(ge=0)
    precision: float | None = Field(default=None, ge=0, le=1)
    recall: float | None = Field(default=None, ge=0, le=1)
    f1: float | None = Field(default=None, ge=0, le=1)


class ISACAssertionMetrics(BaseModel):
    """Unsupported-assertion and explicit-abstention metrics."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    expected_unsupported_count: int = Field(ge=0)
    predicted_assertion_count: int = Field(ge=0)
    unsupported_assertion_count: int = Field(ge=0)
    correct_abstention_count: int = Field(ge=0)
    unsupported_assertion_rate: float | None = Field(default=None, ge=0, le=1)
    correct_abstention_rate: float | None = Field(default=None, ge=0, le=1)


class ISACCalibrationMetrics(BaseModel):
    """Metrics for one split or the complete labelled collection."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    activation: ISACBinaryMetrics
    risk_rules: ISACSetMetrics
    citations: ISACSetMetrics
    unsupported_assertions: ISACAssertionMetrics
    correct_abstention_rate: float | None = Field(default=None, ge=0, le=1)
    abstention_case_count: int = Field(ge=0)
    stability_case_count: int = Field(ge=0)
    inter_run_stability: float | None = Field(default=None, ge=0, le=1)


class ISACCalibrationReport(BaseModel):
    """Descriptive calibration report; it is not a domain benchmark claim."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    evaluation_kind: Literal["descriptive_calibration"] = "descriptive_calibration"
    profile_version: str = Field(min_length=1)
    annotation_sources: list[str] = Field(min_length=1)
    overall: ISACCalibrationMetrics
    by_split: dict[str, ISACCalibrationMetrics] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


def prediction_from_claims_result(
    result: ExtractClaimsResult,
    *,
    case_id: str | None = None,
    run_id: str | None = None,
) -> ISACPrediction:
    """Adapt a normalized claims artifact into the calibration representation."""

    activation = result.domain_profile_activation
    detected = activation is not None and activation.effective_profile is DomainProfileName.ISAC_PHY
    risk_rule_ids = []
    citations: list[ISACCitation] = []
    assertion_ids: list[str] = []
    if result.isac_analysis is not None:
        analysis = result.isac_analysis
        if analysis.system_type.value != "unknown" or analysis.classification_citations:
            classification_id = "classification:system_type"
            _append_unique_string(assertion_ids, classification_id)
            _append_unique_citations(
                citations,
                _citations_for_target(classification_id, analysis.classification_citations),
            )
        for metric in analysis.metrics:
            target_id = f"metric:{metric.canonical_name}"
            _append_unique_string(assertion_ids, target_id)
            _append_unique_citations(citations, _citations_for_target(target_id, metric.citations))
        for assumption in analysis.assumptions:
            target_id = f"assumption:{assumption.name}"
            _append_unique_string(assertion_ids, target_id)
            _append_unique_citations(citations, _citations_for_target(target_id, assumption.citations))
        for finding in analysis.findings:
            if finding.status is not DomainFindingStatus.UNKNOWN:
                _append_unique_string(assertion_ids, finding.rule_id)
            if finding.status is DomainFindingStatus.RISK:
                _append_unique_string(risk_rule_ids, finding.rule_id)
            _append_unique_citations(citations, _citations_for_target(finding.rule_id, finding.citations))
    return ISACPrediction(
        case_id=case_id or result.run_id,
        detected=detected,
        risk_rule_ids=risk_rule_ids,
        citations=citations,
        assertion_ids=assertion_ids,
        run_id=run_id or result.run_id,
    )


def evaluate_isac_calibration(
    cases: Sequence[ISACCalibrationCase],
    *,
    profile_version: str = ISAC_PROFILE_VERSION,
) -> ISACCalibrationReport:
    """Evaluate explicit labels without learning or changing detector behavior."""

    if not cases:
        raise ValueError("at least one ISAC calibration case is required")
    case_ids = [case.label.case_id for case in cases]
    if len(set(case_ids)) != len(case_ids):
        raise ValueError("ISAC calibration case IDs must be unique")

    overall = _metrics(cases)
    by_split = {
        split.value: _metrics([case for case in cases if case.label.split is split])
        for split in ISACCaseSplit
        if any(case.label.split is split for case in cases)
    }
    warnings: list[str] = []
    present_splits = {case.label.split for case in cases}
    if ISACCaseSplit.CALIBRATION not in present_splits:
        warnings.append("No calibration split is present; threshold tuning is not supported by this report.")
    if ISACCaseSplit.HELD_OUT not in present_splits:
        warnings.append("No held_out split is present; generalization is not assessed.")
    if ISACCaseSplit.NEGATIVE not in present_splits:
        warnings.append("No negative split is present; false activation rate is incomplete.")
    if overall.stability_case_count == 0:
        warnings.append("No case has multiple predictions; inter-run stability is not assessed.")
    if overall.citations.expected_count == 0:
        warnings.append("No citation labels are present; citation accuracy is not assessed.")
    if overall.unsupported_assertions.expected_unsupported_count == 0:
        warnings.append("No unsupported assertion labels are present; UAR/CAR are not assessed.")

    return ISACCalibrationReport(
        profile_version=profile_version,
        annotation_sources=sorted({case.label.annotation_source for case in cases}),
        overall=overall,
        by_split=by_split,
        warnings=warnings,
    )


def _metrics(cases: Sequence[ISACCalibrationCase]) -> ISACCalibrationMetrics:
    activation_counts = {"tp": 0, "fp": 0, "tn": 0, "fn": 0}
    expected_risks: set[tuple[str, str]] = set()
    predicted_risks: set[tuple[str, str]] = set()
    expected_citations: set[tuple[str, str, str, str, str]] = set()
    predicted_citations: set[tuple[str, str, str, str, str]] = set()
    expected_unsupported: set[tuple[str, str]] = set()
    predicted_assertions: set[tuple[str, str]] = set()
    abstention_count = 0
    correct_abstentions = 0
    stability_cases = 0
    stable_cases = 0

    for case in cases:
        label = case.label
        primary = case.predictions[0]
        if label.expected_isac and primary.detected:
            activation_counts["tp"] += 1
        elif label.expected_isac:
            activation_counts["fn"] += 1
        elif primary.detected:
            activation_counts["fp"] += 1
        else:
            activation_counts["tn"] += 1

        expected_risks.update((label.case_id, rule_id) for rule_id in label.expected_risk_rule_ids)
        predicted_risks.update((label.case_id, rule_id) for rule_id in primary.risk_rule_ids)
        expected_citations.update((label.case_id, *_citation_key(citation)) for citation in label.expected_citations)
        predicted_citations.update((label.case_id, *_citation_key(citation)) for citation in primary.citations)
        expected_unsupported.update(
            (label.case_id, assertion_id) for assertion_id in label.expected_unsupported_assertion_ids
        )
        predicted_assertions.update((label.case_id, assertion_id) for assertion_id in primary.assertion_ids)
        if label.expected_abstention:
            abstention_count += 1
            if not primary.detected:
                correct_abstentions += 1

        if len(case.predictions) > 1:
            stability_cases += 1
            signatures = {
                (
                    prediction.detected,
                    tuple(sorted(prediction.risk_rule_ids)),
                    tuple(sorted(prediction.assertion_ids)),
                    tuple(sorted(_citation_key(citation) for citation in prediction.citations)),
                )
                for prediction in case.predictions
            }
            stable_cases += int(len(signatures) == 1)

    true_positive_risks = expected_risks & predicted_risks
    false_positive_risks = predicted_risks - expected_risks
    false_negative_risks = expected_risks - predicted_risks
    activation = ISACBinaryMetrics(
        case_count=len(cases),
        true_positive=activation_counts["tp"],
        false_positive=activation_counts["fp"],
        true_negative=activation_counts["tn"],
        false_negative=activation_counts["fn"],
        precision=_ratio(activation_counts["tp"], activation_counts["tp"] + activation_counts["fp"]),
        recall=_ratio(activation_counts["tp"], activation_counts["tp"] + activation_counts["fn"]),
        f1=_f1(
            activation_counts["tp"],
            activation_counts["tp"] + activation_counts["fp"],
            activation_counts["tp"] + activation_counts["fn"],
        ),
        false_activation_rate=_ratio(activation_counts["fp"], activation_counts["fp"] + activation_counts["tn"]),
    )
    risk_rules = ISACSetMetrics(
        expected_count=len(expected_risks),
        predicted_count=len(predicted_risks),
        true_positive=len(true_positive_risks),
        false_positive=len(false_positive_risks),
        false_negative=len(false_negative_risks),
        precision=_ratio(len(true_positive_risks), len(true_positive_risks) + len(false_positive_risks)),
        recall=_ratio(len(true_positive_risks), len(true_positive_risks) + len(false_negative_risks)),
        f1=_f1(
            len(true_positive_risks),
            len(true_positive_risks) + len(false_positive_risks),
            len(true_positive_risks) + len(false_negative_risks),
        ),
    )
    citation_true_positives = expected_citations & predicted_citations
    citation_false_positives = predicted_citations - expected_citations
    citation_false_negatives = expected_citations - predicted_citations
    citations = ISACSetMetrics(
        expected_count=len(expected_citations),
        predicted_count=len(predicted_citations),
        true_positive=len(citation_true_positives),
        false_positive=len(citation_false_positives),
        false_negative=len(citation_false_negatives),
        precision=_ratio(len(citation_true_positives), len(citation_true_positives) + len(citation_false_positives)),
        recall=_ratio(len(citation_true_positives), len(citation_true_positives) + len(citation_false_negatives)),
        f1=_f1(
            len(citation_true_positives),
            len(citation_true_positives) + len(citation_false_positives),
            len(citation_true_positives) + len(citation_false_negatives),
        ),
    )
    unsupported_assertions = expected_unsupported & predicted_assertions
    correctly_abstained = expected_unsupported - predicted_assertions
    unsupported_metrics = ISACAssertionMetrics(
        expected_unsupported_count=len(expected_unsupported),
        predicted_assertion_count=len(predicted_assertions),
        unsupported_assertion_count=len(unsupported_assertions),
        correct_abstention_count=len(correctly_abstained),
        unsupported_assertion_rate=_ratio(len(unsupported_assertions), len(predicted_assertions)),
        correct_abstention_rate=_ratio(len(correctly_abstained), len(expected_unsupported)),
    )
    return ISACCalibrationMetrics(
        activation=activation,
        risk_rules=risk_rules,
        citations=citations,
        unsupported_assertions=unsupported_metrics,
        correct_abstention_rate=_ratio(correct_abstentions, abstention_count),
        abstention_case_count=abstention_count,
        stability_case_count=stability_cases,
        inter_run_stability=_ratio(stable_cases, stability_cases),
    )


def _ratio(numerator: int, denominator: int) -> float | None:
    return round(numerator / denominator, 6) if denominator else None


def _f1(true_positive: int, predicted_total: int, expected_total: int) -> float | None:
    precision = _ratio(true_positive, predicted_total)
    recall = _ratio(true_positive, expected_total)
    if precision is None or recall is None or precision + recall == 0:
        return None
    return round(2 * precision * recall / (precision + recall), 6)


def _citation_key(citation: ISACCitation) -> tuple[str, str, str, str]:
    return (citation.target_id, citation.source_id, citation.support.value, citation.locator)


def _citations_for_target(target_id: str, citations: Sequence[EvidenceCitation]) -> list[ISACCitation]:
    return [
        ISACCitation(
            target_id=target_id,
            source_id=citation.source_id,
            support=citation.support,
            locator=citation.locator,
        )
        for citation in citations
    ]


def _validate_unique_citations(citations: Sequence[ISACCitation], *, field_name: str) -> None:
    keys = [_citation_key(citation) for citation in citations]
    if len(set(keys)) != len(keys):
        raise ValueError(f"{field_name} must not contain duplicate citation records")


def _validate_unique_strings(values: Sequence[str], *, field_name: str) -> None:
    if len(set(values)) != len(values):
        raise ValueError(f"{field_name} must be unique")
    if any(not value.strip() for value in values):
        raise ValueError(f"{field_name} must not contain blank IDs")


def _is_rule_id(value: str) -> bool:
    return len(value) == 9 and value.startswith("ISAC-R") and value[-3:].isdigit()


def load_calibration_cases(
    payload: Mapping[str, object],
    *,
    expected_profile_version: str = ISAC_PROFILE_VERSION,
) -> list[ISACCalibrationCase]:
    """Validate a versioned JSON fixture payload and return its labelled cases."""

    profile_version = payload.get("profile_version")
    if not isinstance(profile_version, str) or not profile_version.strip():
        raise ValueError("ISAC calibration fixture must contain a non-empty profile_version")
    if profile_version != expected_profile_version:
        raise ValueError(
            f"ISAC calibration fixture profile_version {profile_version!r} does not match "
            f"expected profile {expected_profile_version!r}."
        )
    raw_cases = payload.get("cases")
    if not isinstance(raw_cases, list):
        raise ValueError("ISAC calibration fixture must contain a cases list")
    return [ISACCalibrationCase.model_validate(case) for case in raw_cases]


def _append_unique_string(values: list[str], value: str) -> None:
    if value not in values:
        values.append(value)


def _append_unique_citations(values: list[ISACCitation], citations: Sequence[ISACCitation]) -> None:
    existing = {_citation_key(citation) for citation in values}
    for citation in citations:
        key = _citation_key(citation)
        if key not in existing:
            values.append(citation)
            existing.add(key)
