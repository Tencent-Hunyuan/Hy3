from pathlib import Path

import pytest

from hy3_accesslens import AccessLensService, Settings
from hy3_accesslens.models import FixPlan, FixStep, Hy3Review, ReviewPriority, ScanReport


class FakeHy3Reasoner:
    async def review(self, report: ScanReport, context: str) -> Hy3Review:
        first = report.findings[0]
        return Hy3Review(
            summary=f"{len(report.findings)} barriers found for {context}",
            priorities=[
                ReviewPriority(
                    finding_id=first.finding_id,
                    priority="p0",
                    user_impact="A screen-reader user may miss essential content.",
                    recommendation="Add a concise accessible name.",
                )
            ],
            manual_checks=["Confirm the reading order with a screen reader."],
            model="hy3-test",
        )

    async def plan_fixes(self, report: ScanReport, finding_ids: list[str]) -> FixPlan:
        return FixPlan(
            objective="Remove the selected barriers without changing behavior.",
            steps=[
                FixStep(
                    finding_id=finding_id,
                    change="Add the missing accessible attribute.",
                    rationale="Expose the control purpose to assistive technology.",
                    verification="Re-run accesslens_scan_file and perform a manual keyboard check.",
                )
                for finding_id in finding_ids
            ],
            model="hy3-test",
        )


@pytest.mark.asyncio
async def test_user_can_review_static_evidence_with_hy3_without_losing_findings(
    tmp_path: Path,
) -> None:
    page = tmp_path / "login.html"
    page.write_text(
        "<html lang='en'><head><title>Login</title></head>"
        "<body><img src='logo.png'><button></button></body></html>",
        encoding="utf-8",
    )
    service = AccessLensService(
        Settings(allowed_roots=(tmp_path,)), reasoner=FakeHy3Reasoner()
    )

    review = await service.review_file(page, context="sign-in flow")

    assert {finding.rule_id for finding in review.scan.findings} == {
        "button-name",
        "image-alt",
    }
    assert review.analysis.summary == "2 barriers found for sign-in flow"
    assert review.analysis.model == "hy3-test"
    assert review.analysis.priorities[0].finding_id in {
        finding.finding_id for finding in review.scan.findings
    }


@pytest.mark.asyncio
async def test_user_can_request_a_fix_plan_only_for_current_finding_ids(tmp_path: Path) -> None:
    page = tmp_path / "login.html"
    page.write_text(
        "<html lang='en'><head><title>Login</title></head>"
        "<body><button></button></body></html>",
        encoding="utf-8",
    )
    service = AccessLensService(
        Settings(allowed_roots=(tmp_path,)), reasoner=FakeHy3Reasoner()
    )
    finding_id = service.scan_file(page).findings[0].finding_id

    result = await service.plan_fixes(page, [finding_id])

    assert result.plan.steps[0].finding_id == finding_id
    assert result.scan.findings[0].finding_id == finding_id

    with pytest.raises(ValueError, match="Unknown finding id"):
        await service.plan_fixes(page, ["invented:1"])
