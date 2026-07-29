from __future__ import annotations

import importlib.util
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_hy3_endpoint.py"
SPEC = importlib.util.spec_from_file_location("check_hy3_endpoint", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class ConfigTests(unittest.TestCase):
    def test_dry_run_allows_missing_key(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=True):
            config = MODULE.Config.from_env(timeout=1, require_key=False)
        self.assertEqual(config.model, "hy3")
        self.assertEqual(config.api_key, "")

    def test_rejects_non_https_url(self) -> None:
        with mock.patch.dict(
            os.environ,
            {"HY3_API_KEY": "test", "HY3_BASE_URL": "http://example.com/v1"},
            clear=True,
        ):
            with self.assertRaises(MODULE.CheckError):
                MODULE.Config.from_env(timeout=1, require_key=True)

    def test_rejects_wrong_model(self) -> None:
        with mock.patch.dict(
            os.environ,
            {"HY3_API_KEY": "test", "HY3_MODEL": "another-model"},
            clear=True,
        ):
            with self.assertRaises(MODULE.CheckError):
                MODULE.Config.from_env(timeout=1, require_key=True)


class EndpointClientTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = MODULE.Config(
            api_key="secret-test-key",
            base_url="https://example.com/v1",
            model="hy3",
            timeout=1,
        )

    @staticmethod
    def transport(request, timeout):
        del timeout
        path = request.full_url.removeprefix("https://example.com/v1")
        fixtures = {
            "/models": {"data": [{"id": "hy3"}]},
            "/chat/completions": {
                "choices": [{"message": {"content": "HY3_CHAT_OK"}}]
            },
            "/responses": {
                "output": [
                    {
                        "content": [
                            {"type": "output_text", "text": "HY3_RESPONSES_OK"}
                        ]
                    }
                ]
            },
        }
        return 200, json.dumps(fixtures[path]).encode()

    def test_all_protocol_parsers(self) -> None:
        client = MODULE.EndpointClient(self.config, self.transport)
        self.assertEqual(client.check_models(), 1)
        self.assertEqual(client.check_chat(), "HY3_CHAT_OK")
        self.assertEqual(client.check_responses(), "HY3_RESPONSES_OK")

    def test_redacts_key(self) -> None:
        text = MODULE._redact(
            "Authorization: Bearer secret-test-key", "secret-test-key"
        )
        self.assertNotIn("secret-test-key", text)


if __name__ == "__main__":
    unittest.main()
