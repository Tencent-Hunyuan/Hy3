from __future__ import annotations

import random

import pytest
from common import Hy3Config, call_with_retry, is_retryable, redact


class RetryableError(Exception):
    status_code = 429


class FatalError(Exception):
    status_code = 401


def test_config_requires_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("HY3_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="HY3_API_KEY"):
        Hy3Config.from_env()


def test_config_defaults_in_demo(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("HY3_API_KEY", raising=False)
    monkeypatch.delenv("HY3_BASE_URL", raising=False)
    monkeypatch.delenv("HY3_MODEL", raising=False)
    config = Hy3Config.from_env(require_key=False)
    assert config.model == "hy3"
    assert config.base_url.endswith("/v1")


def test_retry_is_bounded_and_succeeds() -> None:
    attempts = 0
    sleeps: list[float] = []

    def operation() -> str:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise RetryableError
        return "ok"

    result = call_with_retry(
        operation,
        max_attempts=4,
        sleep=sleeps.append,
        rng=random.Random(7),
    )
    assert result == "ok"
    assert attempts == 3
    assert len(sleeps) == 2


def test_auth_error_is_not_retried() -> None:
    attempts = 0

    def operation() -> None:
        nonlocal attempts
        attempts += 1
        raise FatalError

    with pytest.raises(FatalError):
        call_with_retry(operation, max_attempts=4, sleep=lambda _: None)
    assert attempts == 1
    assert not is_retryable(FatalError())


def test_redaction_never_returns_full_secret() -> None:
    secret = "demo-secret-value-for-redaction"
    masked = redact(secret)
    assert secret not in masked
    assert "..." in masked
