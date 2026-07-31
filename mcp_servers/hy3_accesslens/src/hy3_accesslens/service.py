from pathlib import Path

from .config import Settings
from .models import (
    AccessibilityReview,
    ComparisonReport,
    FixPlanReport,
    RuleDelta,
    ScanReport,
)
from .reasoner import Hy3Reasoner
from .safe_fs import read_safe_source
from .scanner import scan_markup


class AccessLensService:
    """Application boundary used by MCP tools and direct Python callers."""

    def __init__(self, settings: Settings, reasoner: Hy3Reasoner | None = None) -> None:
        self.settings = settings
        self.reasoner = reasoner

    def scan_file(self, path: Path | str) -> ScanReport:
        source = read_safe_source(path, self.settings)
        return scan_markup(
            source.content,
            source.path.name,
            max_findings=self.settings.max_findings,
        )

    async def review_file(self, path: Path | str, context: str = "") -> AccessibilityReview:
        reasoner = self._require_reasoner()
        report = self.scan_file(path)
        analysis = await reasoner.review(report, context[:500])
        return AccessibilityReview(scan=report, analysis=analysis)

    async def plan_fixes(self, path: Path | str, finding_ids: list[str]) -> FixPlanReport:
        reasoner = self._require_reasoner()
        if len(finding_ids) > self.settings.max_finding_ids:
            raise ValueError(
                f"At most {self.settings.max_finding_ids} finding IDs may be requested"
            )
        if len(finding_ids) != len(set(finding_ids)):
            raise ValueError("Finding IDs must not contain duplicates")
        report = self.scan_file(path)
        current_ids = {finding.finding_id for finding in report.findings}
        unknown = [finding_id for finding_id in finding_ids if finding_id not in current_ids]
        if unknown:
            raise ValueError(f"Unknown finding id(s): {', '.join(unknown)}")
        if not finding_ids:
            raise ValueError("At least one finding id is required")
        plan = await reasoner.plan_fixes(report, finding_ids)
        return FixPlanReport(scan=report, plan=plan)

    def compare_files(self, before_path: Path | str, after_path: Path | str) -> ComparisonReport:
        before = self.scan_file(before_path)
        after = self.scan_file(after_path)

        def rule_counts(report: ScanReport) -> dict[str, int]:
            counts: dict[str, int] = {}
            for finding in report.findings:
                counts[finding.rule_id] = counts.get(finding.rule_id, 0) + 1
            return counts

        before_counts = rule_counts(before)
        after_counts = rule_counts(after)
        all_rules = before_counts.keys() | after_counts.keys()
        resolved = sorted(
            rule for rule in all_rules if before_counts.get(rule, 0) > after_counts.get(rule, 0)
        )
        introduced = sorted(
            rule for rule in all_rules if after_counts.get(rule, 0) > before_counts.get(rule, 0)
        )
        severity_by_rule = {
            finding.rule_id: finding.severity
            for finding in (*before.findings, *after.findings)
        }
        rule_deltas = [
            RuleDelta(
                rule_id=rule,
                severity=severity_by_rule[rule],
                before_count=before_counts.get(rule, 0),
                after_count=after_counts.get(rule, 0),
                delta=after_counts.get(rule, 0) - before_counts.get(rule, 0),
            )
            for rule in sorted(all_rules)
            if before_counts.get(rule, 0) != after_counts.get(rule, 0)
        ]
        introduced_high = any(
            delta.delta > 0 and delta.severity == "high" for delta in rule_deltas
        )
        if introduced_high or (introduced and not resolved):
            verdict = "regressed"
        elif introduced and resolved:
            verdict = "needs_review"
        elif resolved:
            verdict = "improved"
        else:
            verdict = "unchanged"
        return ComparisonReport(
            before=before,
            after=after,
            resolved_rules=resolved,
            introduced_rules=introduced,
            rule_deltas=rule_deltas,
            verdict=verdict,
        )

    def _require_reasoner(self) -> Hy3Reasoner:
        if self.reasoner is None:
            raise RuntimeError("Hy3 reasoning is not configured; set HY3_API_KEY")
        return self.reasoner
