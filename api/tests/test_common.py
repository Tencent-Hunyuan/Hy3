from __future__ import annotations

import os
import unittest
from pathlib import Path
from unittest.mock import patch

from api.examples.common import (
    Hy3Settings,
    call_with_retry,
    reasoning_extra_body,
)


class Hy3SettingsTests(unittest.TestCase):
    def test_self_hosted_defaults_do_not_require_a_real_api_key(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            settings = Hy3Settings.from_env()

        self.assertEqual(settings.provider, "self_hosted")
        self.assertEqual(settings.base_url, "http://127.0.0.1:8000/v1")
        self.assertEqual(settings.api_key, "EMPTY")
        self.assertEqual(settings.model, "hy3")
        self.assertEqual(settings.timeout, 60.0)

    def test_cloud_provider_requires_api_key(self) -> None:
        env = {
            "HY3_PROVIDER": "tokenhub",
            "HY3_BASE_URL": "https://tokenhub.tencentmaas.com/v1",
        }
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(ValueError, "HY3_API_KEY"):
                Hy3Settings.from_env()

    def test_provider_and_timeout_are_validated(self) -> None:
        with patch.dict(os.environ, {"HY3_PROVIDER": "unknown"}, clear=True):
            with self.assertRaisesRegex(ValueError, "HY3_PROVIDER"):
                Hy3Settings.from_env()

        with patch.dict(os.environ, {"HY3_TIMEOUT": "0"}, clear=True):
            with self.assertRaisesRegex(ValueError, "HY3_TIMEOUT"):
                Hy3Settings.from_env()

    def test_explicit_cloud_configuration_is_preserved(self) -> None:
        env = {
            "HY3_PROVIDER": "token_plan",
            "HY3_BASE_URL": "https://api.lkeap.cloud.tencent.com/plan/v3",
            "HY3_API_KEY": "test-placeholder-key",
            "HY3_MODEL": "hy3-preview",
            "HY3_TIMEOUT": "90",
        }
        with patch.dict(os.environ, env, clear=True):
            settings = Hy3Settings.from_env()

        self.assertEqual(settings.provider, "token_plan")
        self.assertEqual(settings.base_url, env["HY3_BASE_URL"])
        self.assertEqual(settings.api_key, env["HY3_API_KEY"])
        self.assertEqual(settings.model, "hy3-preview")
        self.assertEqual(settings.timeout, 90.0)


class ReasoningArgumentsTests(unittest.TestCase):
    def test_cloud_provider_uses_top_level_reasoning_effort(self) -> None:
        self.assertEqual(
            reasoning_extra_body("high", "tokenhub"),
            {"reasoning_effort": "high"},
        )
        self.assertEqual(
            reasoning_extra_body("low", "token_plan"),
            {"reasoning_effort": "low"},
        )

    def test_self_hosted_provider_uses_chat_template_kwargs(self) -> None:
        self.assertEqual(
            reasoning_extra_body("no_think", "self_hosted"),
            {"chat_template_kwargs": {"reasoning_effort": "no_think"}},
        )

    def test_reasoning_mode_is_validated(self) -> None:
        with self.assertRaisesRegex(ValueError, "reasoning effort"):
            reasoning_extra_body("maximum", "tokenhub")


class RetryTests(unittest.TestCase):
    class HttpError(RuntimeError):
        def __init__(self, status_code: int) -> None:
            super().__init__(f"HTTP {status_code}")
            self.status_code = status_code

    def test_rate_limit_is_retried_until_operation_succeeds(self) -> None:
        attempts = 0
        delays: list[float] = []

        def operation() -> str:
            nonlocal attempts
            attempts += 1
            if attempts < 3:
                raise self.HttpError(429)
            return "success"

        result = call_with_retry(
            operation,
            max_attempts=4,
            base_delay=1.0,
            max_delay=10.0,
            sleep_fn=delays.append,
            random_fn=lambda: 0.25,
        )

        self.assertEqual(result, "success")
        self.assertEqual(attempts, 3)
        self.assertEqual(delays, [1.25, 2.25])

    def test_authentication_error_is_not_retried(self) -> None:
        attempts = 0

        def operation() -> None:
            nonlocal attempts
            attempts += 1
            raise self.HttpError(401)

        with self.assertRaises(self.HttpError):
            call_with_retry(
                operation,
                max_attempts=4,
                sleep_fn=lambda _: self.fail("401 must not sleep"),
            )

        self.assertEqual(attempts, 1)

    def test_network_error_stops_after_max_attempts(self) -> None:
        attempts = 0
        delays: list[float] = []

        def operation() -> None:
            nonlocal attempts
            attempts += 1
            raise ConnectionError("network down")

        with self.assertRaisesRegex(ConnectionError, "network down"):
            call_with_retry(
                operation,
                max_attempts=3,
                base_delay=2.0,
                max_delay=3.0,
                sleep_fn=delays.append,
                random_fn=lambda: 0.5,
            )

        self.assertEqual(attempts, 3)
        self.assertEqual(delays, [2.5, 3.0])

    def test_retry_arguments_are_validated(self) -> None:
        with self.assertRaisesRegex(ValueError, "max_attempts"):
            call_with_retry(lambda: "never", max_attempts=0)
        with self.assertRaisesRegex(ValueError, "base_delay"):
            call_with_retry(lambda: "never", base_delay=-1)


class DocumentationCoverageTests(unittest.TestCase):
    api_dir = Path(__file__).resolve().parents[1]

    def test_quickstart_covers_every_issue_requirement(self) -> None:
        text = (self.api_dir / "quickstart.md").read_text(encoding="utf-8")
        required_terms = (
            "Base URL",
            "API Key",
            "HY3_MODEL",
            "速率限制",
            "curl",
            "OpenAI Python SDK",
            "temperature",
            "top_p",
            "max_tokens",
            "stop",
            "tools",
            "reasoning_effort",
            "常见报错",
            "401",
            "429",
        )
        for term in required_terms:
            with self.subTest(term=term):
                self.assertIn(term, text)

    def test_each_example_has_request_parsing_and_sample_output(self) -> None:
        names = (
            "01_basic_chat",
            "02_streaming",
            "03_latency_comparison",
            "04_tool_calling",
            "05_reasoning_mode",
            "06_error_handling_retry",
        )
        for name in names:
            with self.subTest(name=name):
                markdown = (
                    self.api_dir / "examples" / f"{name}.md"
                ).read_text(encoding="utf-8")
                self.assertIn("完整请求", markdown)
                self.assertIn("响应解析", markdown)
                self.assertIn("示例输出", markdown)
                self.assertTrue(
                    (self.api_dir / "examples" / f"{name}.py").exists()
                )


if __name__ == "__main__":
    unittest.main()
