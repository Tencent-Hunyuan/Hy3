"""Foundational data models shared by tools and application services."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SCHEMA_VERSION = "1.10"


class StrictModel(BaseModel):
    """Base model that rejects undeclared model output fields."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class SourceType(StrEnum):
    PDF = "pdf"
    MARKDOWN = "markdown"
    TEXT = "text"
    CSV = "csv"
    JSON = "json"
    JSONL = "jsonl"
    YAML = "yaml"
    LOG = "log"


class EvidenceKind(StrEnum):
    OBSERVED = "observed"
    DETERMINISTICALLY_DERIVED = "deterministically_derived"
    COMPUTED = "computed"
    INFERRED = "inferred"
    SPECULATIVE = "speculative"
    UNKNOWN = "unknown"


class RunStatus(StrEnum):
    CREATED = "created"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ClaimType(StrEnum):
    MAIN_RESULT = "main_result"
    ABLATION = "ablation"
    BASELINE = "baseline"
    DATASET = "dataset"
    METHOD = "method"
    EFFICIENCY = "efficiency"
    LIMITATION = "limitation"
    OTHER = "other"


class EvidenceSupport(StrEnum):
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"
    MENTIONS = "mentions"
    MISSING = "missing"
    UNCLEAR = "unclear"


class EvidenceGraphNodeType(StrEnum):
    CLAIM = "claim"
    ASSUMPTION = "assumption"
    EXPERIMENT = "experiment"
    METRIC = "metric"
    REPORTED_RESULT = "reported_result"
    REPRODUCTION_RESULT = "reproduction_result"
    REPRODUCTION_RUN = "reproduction_run"
    ARTIFACT = "artifact"
    PROJECT_CONTEXT = "project_context"
    EVIDENCE_GAP = "evidence_gap"
    ASSESSMENT = "assessment"


class EvidenceGraphEdgeType(StrEnum):
    REPORTED_BY = "reported_by"
    MEASURED_BY = "measured_by"
    SUPPORTS = "supports"
    PARTIALLY_SUPPORTS = "partially_supports"
    CONTRADICTS = "contradicts"
    DERIVED_FROM = "derived_from"
    DEPENDS_ON = "depends_on"
    INVALIDATED_BY = "invalidated_by"
    MISSING_FOR = "missing_for"
    TRANSFERRED_TO = "transferred_to"


class DifferenceSeverity(StrEnum):
    NONE = "none"
    MINOR = "minor"
    MATERIAL = "material"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


class MetricScale(StrEnum):
    FRACTION = "fraction"
    PERCENTAGE = "percentage"
    LINEAR = "linear"
    DECIBEL = "decibel"
    UNKNOWN = "unknown"


class ReliabilityBand(StrEnum):
    STRONG = "strong"
    MODERATE = "moderate"
    WEAK = "weak"
    INSUFFICIENT = "insufficient"


class DimensionAssessmentStatus(StrEnum):
    ASSESSED = "assessed"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class MetricComparisonStatus(StrEnum):
    COMPUTED = "computed"
    MISSING_PAPER_VALUE = "missing_paper_value"
    UNMATCHED_REPRODUCTION_METRIC = "unmatched_reproduction_metric"
    AMBIGUOUS_REPRODUCTION_GROUP = "ambiguous_reproduction_group"
    METRIC_ALIAS_MISMATCH = "metric_alias_mismatch"
    UNRESOLVED_METRIC_SCALE = "unresolved_metric_scale"
    INCOMPATIBLE_METRIC_SCALE = "incompatible_metric_scale"


class SettingCheckStatus(StrEnum):
    MATCH = "match"
    MISMATCH = "mismatch"
    AMBIGUOUS = "ambiguous"
    MISSING_IN_PAPER = "missing_in_paper"
    MISSING_IN_REPRODUCTION = "missing_in_reproduction"


class ReliabilityDimension(StrEnum):
    RESULT_AGREEMENT = "reproduction_result_agreement"
    SETUP_TRANSPARENCY = "experiment_setup_transparency"
    BASELINE_FAIRNESS = "baseline_fairness"
    ABLATION_QUALITY = "ablation_quality"
    STATISTICAL_REPORTING = "statistical_reporting"
    DATA_IMPLEMENTATION_AVAILABILITY = "data_implementation_availability"


class AssessmentScope(StrEnum):
    PAPER_ONLY = "paper_only"
    PAPER_AND_REPRODUCTION = "paper_and_reproduction"


class SourceReference(StrictModel):
    """Stable location of evidence in an input source."""

    source_id: str = Field(min_length=1, description="Stable identifier within the run")
    source_path: str = Field(min_length=1, description="Canonical source path recorded by the workspace")
    source_type: SourceType
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$", description="SHA-256 of the source content")
    page: int | None = Field(default=None, ge=1)
    section: str | None = None
    line_start: int | None = Field(default=None, ge=1)
    line_end: int | None = Field(default=None, ge=1)
    row_start: int | None = Field(default=None, ge=1)
    row_end: int | None = Field(default=None, ge=1)
    column: str | None = None
    excerpt: str | None = Field(default=None, max_length=1000)


class EvidenceItem(StrictModel):
    statement: str = Field(min_length=1)
    kind: EvidenceKind
    source_references: list[SourceReference] = Field(default_factory=list)


class ArtifactReference(StrictModel):
    run_id: str = Field(min_length=1)
    artifact_type: str = Field(min_length=1)
    relative_path: str = Field(min_length=1)
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    payload_hash: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    schema_version: str = SCHEMA_VERSION


class ArtifactIntegrity(StrictModel):
    algorithm: Literal["sha256"] = "sha256"
    payload_hash: str = Field(pattern=r"^[0-9a-f]{64}$")


class ParentArtifactReference(ArtifactReference):
    role: str = Field(min_length=1)


class ArtifactAuditEntry(ParentArtifactReference):
    direct_parents: list[ParentArtifactReference] = Field(default_factory=list)


class ToolWarning(StrictModel):
    code: str = Field(min_length=1)
    message: str = Field(min_length=1)
    source_references: list[SourceReference] = Field(default_factory=list)


class ToolResultBase(StrictModel):
    run_id: str = Field(min_length=1)
    schema_version: str = SCHEMA_VERSION
    artifact_integrity: ArtifactIntegrity | None = None
    parent_artifacts: list[ParentArtifactReference] = Field(default_factory=list)
    sources: list[SourceReference] = Field(default_factory=list)
    warnings: list[ToolWarning] = Field(default_factory=list)
    artifacts: list[ArtifactReference] = Field(default_factory=list)


class EvidenceCitation(StrictModel):
    """A compact citation emitted by Hy3 that points to a loaded source."""

    source_id: str = Field(min_length=1)
    support: EvidenceSupport
    locator: str = Field(min_length=1, max_length=200)
    quote_or_value: str | None = Field(default=None, max_length=500)
    rationale: str = Field(min_length=1, max_length=1000)
    source_reference: SourceReference | None = Field(
        default=None,
        description="Server-validated full reference for the cited source segment.",
    )


GraphProperty = str | int | float | bool | None


class EvidenceGraphNode(StrictModel):
    node_id: str = Field(min_length=1, max_length=200)
    node_type: EvidenceGraphNodeType
    label: str = Field(min_length=1, max_length=500)
    evidence_kind: EvidenceKind
    source_references: list[SourceReference] = Field(default_factory=list)
    properties: dict[str, GraphProperty] = Field(default_factory=dict)


class EvidenceGraphEdge(StrictModel):
    edge_id: str = Field(min_length=1, max_length=200)
    edge_type: EvidenceGraphEdgeType
    source_node_id: str = Field(min_length=1, max_length=200)
    target_node_id: str = Field(min_length=1, max_length=200)
    evidence_kind: EvidenceKind
    rationale: str = Field(min_length=1, max_length=1000)
    source_references: list[SourceReference] = Field(default_factory=list)


class EvidenceGraphMetrics(StrictModel):
    claim_evidence_coverage: float = Field(ge=0, le=1)
    contradiction_ratio: float = Field(ge=0, le=1)
    orphan_claim_count: int = Field(ge=0)
    source_closure_ratio: float = Field(ge=0, le=1)
    experiment_setting_coverage: float = Field(ge=0, le=1)
    reproduction_support_ratio: float = Field(ge=0, le=1)
    invalidated_assumption_count: int = Field(ge=0)


class ReproClaim(StrictModel):
    claim_id: str = Field(min_length=1)
    claim_type: ClaimType
    statement: str = Field(min_length=1)
    reported_value: str | None = None
    conditions: list[str] = Field(default_factory=list)
    citations: list[EvidenceCitation] = Field(default_factory=list)
    reproducibility_impact: str = Field(min_length=1)


class ExperimentSetting(StrictModel):
    name: str = Field(min_length=1)
    value: str | None = None
    disclosed: bool
    citations: list[EvidenceCitation] = Field(default_factory=list)


class MissingDetail(StrictModel):
    item: str = Field(min_length=1)
    impact: str = Field(min_length=1)
    severity: DifferenceSeverity
    citations: list[EvidenceCitation] = Field(default_factory=list)


class ExtractClaimsResult(ToolResultBase):
    summary: str = Field(min_length=1)
    core_claims: list[ReproClaim] = Field(default_factory=list)
    experiment_settings: list[ExperimentSetting] = Field(default_factory=list)
    missing_details: list[MissingDetail] = Field(default_factory=list)
    evidence_quality_notes: list[str] = Field(default_factory=list)


class MetricComparison(StrictModel):
    metric: str = Field(min_length=1)
    canonical_metric: str | None = None
    reproduction_source_id: str | None = None
    reproduction_column: str | None = None
    paper_value: float | None = None
    normalized_paper_value: float | None = None
    reproduced_value: float | None = None
    reproduced_stddev: float | None = Field(default=None, ge=0)
    sample_count: int | None = Field(default=None, ge=1)
    absolute_delta: float | None = None
    relative_delta_percent: float | None = None
    unit: str | None = None
    paper_scale: MetricScale = MetricScale.UNKNOWN
    reproduction_scale: MetricScale = MetricScale.UNKNOWN
    normalized_scale: MetricScale = MetricScale.UNKNOWN
    scale_conversion: str | None = None
    higher_is_better: bool | None = None
    computation_status: MetricComparisonStatus = MetricComparisonStatus.UNMATCHED_REPRODUCTION_METRIC
    severity: DifferenceSeverity
    conclusion: str = Field(min_length=1)
    citations: list[EvidenceCitation] = Field(default_factory=list)


class SettingDifference(StrictModel):
    setting: str = Field(min_length=1)
    paper_value: str | None = None
    reproduction_value: str | None = None
    severity: DifferenceSeverity
    likely_effect: str = Field(min_length=1)
    citations: list[EvidenceCitation] = Field(default_factory=list)


class DeterministicSettingCheck(StrictModel):
    setting: str = Field(min_length=1)
    paper_values: list[str] = Field(default_factory=list)
    reproduction_values: list[str] = Field(default_factory=list)
    status: SettingCheckStatus
    paper_citations: list[EvidenceCitation] = Field(default_factory=list)
    reproduction_citations: list[EvidenceCitation] = Field(default_factory=list)


class CompareReproductionResult(ToolResultBase):
    claims_run_id: str | None = None
    group_filters: dict[str, str] = Field(default_factory=dict)
    summary: str = Field(min_length=1)
    metric_comparisons: list[MetricComparison] = Field(default_factory=list)
    deterministic_setting_checks: list[DeterministicSettingCheck] = Field(default_factory=list)
    setting_differences: list[SettingDifference] = Field(default_factory=list)
    supported_claim_ids: list[str] = Field(default_factory=list)
    contradicted_claim_ids: list[str] = Field(default_factory=list)
    unresolved_questions: list[str] = Field(default_factory=list)
    conclusion_stability: str = Field(min_length=1)


class ScoreDimension(StrictModel):
    name: ReliabilityDimension
    score: float | None = Field(default=None, ge=0, le=100)
    assessment_status: DimensionAssessmentStatus = DimensionAssessmentStatus.ASSESSED
    weight: float = Field(default=0, ge=0, le=1)
    rationale: str = Field(min_length=1)
    citations: list[EvidenceCitation] = Field(default_factory=list)
    evidence_gaps: list[str] = Field(default_factory=list)


class ReliabilityScoreResult(ToolResultBase):
    group_filters: dict[str, str] = Field(default_factory=dict)
    overall_score: float | None = Field(default=None, ge=0, le=100)
    reliability_band: ReliabilityBand
    conclusion_confidence: float = Field(ge=0, le=1)
    assessment_scope: AssessmentScope = AssessmentScope.PAPER_ONLY
    evidence_coverage: float = Field(default=0, ge=0, le=1)
    rubric_coverage: float = Field(default=0, ge=0, le=1)
    summary: str = Field(min_length=1)
    dimensions: list[ScoreDimension] = Field(min_length=1)
    reproduction_verdict: str = Field(min_length=1)
    experimental_rigor_verdict: str = Field(min_length=1)
    major_strengths: list[str] = Field(default_factory=list)
    major_risks: list[str] = Field(default_factory=list)
    recommended_checks: list[str] = Field(default_factory=list)


class RenderReportResult(ToolResultBase):
    title: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    report_path: str = Field(min_length=1)
    manifest_path: str = Field(min_length=1)
    source_run_ids: list[str] = Field(min_length=3, max_length=3)
    evidence_graph_run_id: str | None = None
    artifact_inventory: list[ArtifactAuditEntry] = Field(min_length=3)


class BuildEvidenceGraphResult(ToolResultBase):
    summary: str = Field(min_length=1)
    source_run_ids: list[str] = Field(min_length=3, max_length=3)
    nodes: list[EvidenceGraphNode] = Field(default_factory=list)
    edges: list[EvidenceGraphEdge] = Field(default_factory=list)
    metrics: EvidenceGraphMetrics
    graph_validated: bool = False


class RunStatusEvent(StrictModel):
    status: RunStatus
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class RunManifest(StrictModel):
    run_id: str = Field(min_length=1)
    tool_name: str = Field(min_length=1)
    schema_version: str = SCHEMA_VERSION
    artifact_integrity: ArtifactIntegrity | None = None
    status: RunStatus = RunStatus.CREATED
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    status_history: list[RunStatusEvent] = Field(min_length=1)
    sources: list[SourceReference] = Field(default_factory=list)
    parent_artifacts: list[ParentArtifactReference] = Field(default_factory=list)
    artifacts: list[ArtifactReference] = Field(default_factory=list)
    error_code: str | None = None
    error_message: str | None = None
