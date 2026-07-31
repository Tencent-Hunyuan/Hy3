from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AccessLensModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Evidence(AccessLensModel):
    line: int = Field(ge=1)
    snippet: str = Field(min_length=1, max_length=500)


class Finding(AccessLensModel):
    finding_id: str = ""
    rule_id: str
    severity: Literal["high", "medium", "low"]
    message: str
    evidence: Evidence
    manual_check: bool = False
    wcag: list[str] = Field(default_factory=list)


class ScanReport(AccessLensModel):
    source: str
    findings: list[Finding]
    scanned_elements: int = Field(ge=0)
    total_findings: int = Field(default=0, ge=0)
    truncated: bool = False


class ReviewPriority(AccessLensModel):
    finding_id: str
    priority: Literal["p0", "p1", "p2"]
    user_impact: str = Field(min_length=1, max_length=1_000)
    recommendation: str = Field(min_length=1, max_length=1_000)


class SemanticRisk(AccessLensModel):
    risk: str = Field(min_length=1, max_length=1_000)
    evidence: str = Field(min_length=1, max_length=1_000)
    confidence: Literal["low", "medium"]
    manual_verification: str = Field(min_length=1, max_length=1_000)


class Hy3Review(AccessLensModel):
    summary: str = Field(min_length=1, max_length=2_000)
    priorities: list[ReviewPriority] = Field(max_length=200)
    semantic_risks: list[SemanticRisk] = Field(default_factory=list, max_length=5)
    manual_checks: list[str] = Field(max_length=20)
    model: str


class AccessibilityReview(AccessLensModel):
    scan: ScanReport
    analysis: Hy3Review


class FixStep(AccessLensModel):
    finding_id: str
    change: str = Field(min_length=1, max_length=2_000)
    rationale: str = Field(min_length=1, max_length=2_000)
    verification: str = Field(min_length=1, max_length=2_000)


class FixPlan(AccessLensModel):
    objective: str = Field(min_length=1, max_length=2_000)
    steps: list[FixStep] = Field(min_length=1, max_length=50)
    model: str


class FixPlanReport(AccessLensModel):
    scan: ScanReport
    plan: FixPlan


class RuleDelta(AccessLensModel):
    rule_id: str
    severity: Literal["high", "medium", "low"]
    before_count: int = Field(ge=0)
    after_count: int = Field(ge=0)
    delta: int


class ComparisonReport(AccessLensModel):
    before: ScanReport
    after: ScanReport
    resolved_rules: list[str]
    introduced_rules: list[str]
    rule_deltas: list[RuleDelta]
    verdict: Literal["improved", "regressed", "needs_review", "unchanged"]
