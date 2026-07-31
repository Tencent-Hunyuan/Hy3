from __future__ import annotations

import pytest

from scripts.live_validation_security import LiveValidationSecurityError, enforce_live_summary_security
from scripts.run_live_wheel_validation import _execute


def _valid_summary() -> dict[str, object]:
    return {
        "status": "passed",
        "tools": {
            "paper": {
                "run_id": "paper_abc",
                "artifacts": [
                    {
                        "content_hash": "a" * 64,
                        "payload_hash": "b" * 64,
                    }
                ],
                "run_manifest": {"status": "completed"},
            },
            "audit_repository": {
                "execution_preflight": {
                    "status": "denied",
                    "executed": False,
                    "credentials_available": False,
                }
            },
        },
    }


def test_live_summary_security_accepts_redacted_completed_summary() -> None:
    enforce_live_summary_security(_valid_summary())


@pytest.mark.parametrize(
    "mutation",
    [
        lambda summary: summary["tools"]["paper"]["artifacts"][0].update(api_key="secret"),
        lambda summary: summary["tools"]["audit_repository"]["execution_preflight"].update(executed=True),
        lambda summary: summary["tools"]["audit_repository"]["execution_preflight"].update(credentials_available=True),
        lambda summary: summary["tools"]["paper"]["artifacts"][0].update(content_hash="not-a-hash"),
        lambda summary: summary["tools"]["paper"]["run_manifest"].update(status="failed"),
        lambda summary: summary["tools"]["paper"]["artifacts"][0].pop("payload_hash"),
        lambda summary: summary.update(status="failed"),
    ],
)
def test_live_summary_security_fails_closed(mutation) -> None:
    summary = _valid_summary()
    mutation(summary)

    with pytest.raises(LiveValidationSecurityError):
        enforce_live_summary_security(summary)


def test_wheel_live_execution_requires_second_explicit_opt_in(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("REPROSCOPE_RUN_LIVE", "1")
    monkeypatch.setenv("HY3_API_KEY", "placeholder")
    monkeypatch.delenv("REPROSCOPE_ALLOW_CONTROLLED_EXECUTION", raising=False)

    with pytest.raises(RuntimeError, match="default is deny"):
        _execute(tmp_path / "candidate.whl", {"status": "ready_for_live"})


def test_wheel_live_execution_rejects_wheels_outside_dist(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("REPROSCOPE_RUN_LIVE", "1")
    monkeypatch.setenv("REPROSCOPE_ALLOW_CONTROLLED_EXECUTION", "1")
    monkeypatch.setenv("HY3_API_KEY", "placeholder")

    with pytest.raises(RuntimeError, match="under the project dist directory"):
        _execute(tmp_path / "candidate.whl", {"status": "ready_for_live"})


@pytest.mark.parametrize("path", ["reports/foo/..", "%2e%2e/private.json", "reports\nprivate.json"])
def test_live_summary_security_rejects_normalized_private_paths(path: str) -> None:
    summary = _valid_summary()
    summary["tools"]["paper"]["report_path"] = path

    with pytest.raises(LiveValidationSecurityError):
        enforce_live_summary_security(summary)


def test_live_summary_security_rejects_sequence_cycles() -> None:
    summary = _valid_summary()
    cycle: list[object] = []
    cycle.append(cycle)
    summary["cycle"] = cycle

    with pytest.raises(LiveValidationSecurityError, match="Cyclic"):
        enforce_live_summary_security(summary)


def test_live_summary_security_rejects_empty_artifact_lists() -> None:
    summary = _valid_summary()
    summary["tools"]["paper"]["artifacts"] = []

    with pytest.raises(LiveValidationSecurityError, match="must not be empty"):
        enforce_live_summary_security(summary)
