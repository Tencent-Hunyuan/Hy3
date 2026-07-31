from pathlib import Path

import pytest

from hy3_accesslens import AccessLensService, Settings
from hy3_accesslens.hy3_client import Hy3ResponseError, OpenAIHy3Reasoner
from hy3_accesslens.models import ScanReport


class SequenceCompletionPort:
    def __init__(self, responses: list[str]) -> None:
        self.responses = iter(responses)
        self.user_messages: list[str] = []

    async def complete(self, *, system: str, user: str) -> str:
        self.user_messages.append(user)
        return next(self.responses)


@pytest.mark.asyncio
async def test_hy3_review_recovers_once_and_never_receives_a_detected_secret(
    tmp_path: Path,
) -> None:
    page = tmp_path / "account.html"
    page.write_text(
        "<html lang='en'><head><title>Account</title></head>"
        "<body><input value='sk-secret1234567890'></body></html>",
        encoding="utf-8",
    )
    scanner = AccessLensService(Settings(allowed_roots=(tmp_path,)))
    report = scanner.scan_file(page)
    finding_id = report.findings[0].finding_id
    port = SequenceCompletionPort(
        [
            "not json",
            f"""{{
              "summary": "The form is blocked for screen-reader users.",
              "priorities": [{{
                "finding_id": "{finding_id}",
                "priority": "p0",
                "user_impact": "The field purpose is not announced.",
                "recommendation": "Associate a visible label with the field."
              }}],
              "manual_checks": ["Confirm the final label in a screen reader."]
            }}""",
        ]
    )
    reasoner = OpenAIHy3Reasoner(
        Settings(allowed_roots=(tmp_path,), api_key="test", model="hy3"),
        completion_port=port,
    )

    review = await reasoner.review(report, "account settings")

    assert review.model == "hy3"
    assert review.priorities[0].finding_id == finding_id
    assert len(port.user_messages) == 2
    assert all("sk-secret1234567890" not in message for message in port.user_messages)
    assert all("[REDACTED]" in message for message in port.user_messages)


@pytest.mark.asyncio
async def test_hy3_review_rejects_findings_not_present_in_the_static_report() -> None:
    report = ScanReport(source="safe.html", findings=[], scanned_elements=1)
    response = """{
      "summary": "Invented issue.",
      "priorities": [{
        "finding_id": "invented:1",
        "priority": "p1",
        "user_impact": "Unknown.",
        "recommendation": "Unknown."
      }],
      "manual_checks": []
    }"""
    reasoner = OpenAIHy3Reasoner(
        Settings(allowed_roots=(Path.cwd(),), api_key="test"),
        completion_port=SequenceCompletionPort([response, response]),
    )

    with pytest.raises(Hy3ResponseError, match="unknown finding id"):
        await reasoner.review(report, "")


@pytest.mark.asyncio
async def test_hy3_prompt_redacts_quoted_credentials_github_tokens_and_jwts(
    tmp_path: Path,
) -> None:
    github_token = "ghp_" + ("A" * 36)
    api_secret = "supersecret123456"
    jwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.signature1234"
    page = tmp_path / "secrets.html"
    page.write_text(
        "<html lang='en'><head><title>Secrets</title></head><body>"
        f"<input data-api-key='{api_secret}' value='{github_token}'>"
        "</body></html>",
        encoding="utf-8",
    )
    report = AccessLensService(Settings(allowed_roots=(tmp_path,))).scan_file(page)
    finding_id = report.findings[0].finding_id
    response = f"""{{
      "summary": "Review complete.",
      "priorities": [{{
        "finding_id": "{finding_id}",
        "priority": "p1",
        "user_impact": "The purpose may be unclear.",
        "recommendation": "Associate a visible label."
      }}],
      "manual_checks": []
    }}"""
    port = SequenceCompletionPort([response])
    reasoner = OpenAIHy3Reasoner(
        Settings(allowed_roots=(tmp_path,), api_key="test"),
        completion_port=port,
    )

    await reasoner.review(report, f"Authorization: Bearer {jwt}")

    prompt = port.user_messages[0]
    assert api_secret not in prompt
    assert github_token not in prompt
    assert jwt not in prompt
    assert prompt.count("[REDACTED]") >= 3


@pytest.mark.asyncio
async def test_hy3_review_retries_a_non_object_json_response(tmp_path: Path) -> None:
    page = tmp_path / "retry.html"
    page.write_text(
        "<html lang='en'><head><title>Retry</title></head>"
        "<body><button></button></body></html>",
        encoding="utf-8",
    )
    report = AccessLensService(Settings(allowed_roots=(tmp_path,))).scan_file(page)
    finding_id = report.findings[0].finding_id
    valid = f"""{{
      "summary": "Recovered.",
      "priorities": [{{
        "finding_id": "{finding_id}",
        "priority": "p1",
        "user_impact": "The button purpose is unavailable.",
        "recommendation": "Add an accessible name."
      }}],
      "manual_checks": []
    }}"""
    port = SequenceCompletionPort(["[]", valid])
    reasoner = OpenAIHy3Reasoner(
        Settings(allowed_roots=(tmp_path,), api_key="test"),
        completion_port=port,
    )

    review = await reasoner.review(report, "")

    assert review.summary == "Recovered."
    assert len(port.user_messages) == 2


@pytest.mark.asyncio
async def test_hy3_fix_plan_must_cover_each_requested_finding_once(tmp_path: Path) -> None:
    page = tmp_path / "plan.html"
    page.write_text(
        "<html lang='en'><head><title>Plan</title></head>"
        "<body><img src='logo'><button></button></body></html>",
        encoding="utf-8",
    )
    report = AccessLensService(Settings(allowed_roots=(tmp_path,))).scan_file(page)
    first_id, second_id = [finding.finding_id for finding in report.findings]
    incomplete = f"""{{
      "objective": "Repair the page.",
      "steps": [{{
        "finding_id": "{first_id}",
        "change": "Add a name.",
        "rationale": "Expose purpose.",
        "verification": "Re-scan."
      }}]
    }}"""
    reasoner = OpenAIHy3Reasoner(
        Settings(allowed_roots=(tmp_path,), api_key="test"),
        completion_port=SequenceCompletionPort([incomplete, incomplete]),
    )

    with pytest.raises(Hy3ResponseError, match="exactly once"):
        await reasoner.plan_fixes(report, [first_id, second_id])
