import json
import os
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from hy3_message_assistant_mcp.core import (  # noqa: E402
    call_hy3,
    draft_replies_with_hy3,
    extract_action_items_with_hy3,
    generate_inbox_digest_with_hy3,
    normalize_reasoning,
    triage_messages_with_hy3,
)


MESSAGES = json.dumps(
    {
        "message_count": 1,
        "messages": [
            {
                "id": "m1",
                "sender": "mei@example.com",
                "subject": "Confirm demo",
                "body": "Please confirm by noon.",
            }
        ],
    }
)


class CoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.old_dry_run = os.environ.get("HY3_DRY_RUN")
        os.environ["HY3_DRY_RUN"] = "1"

    def tearDown(self) -> None:
        if self.old_dry_run is None:
            os.environ.pop("HY3_DRY_RUN", None)
        else:
            os.environ["HY3_DRY_RUN"] = self.old_dry_run

    def test_normalize_reasoning(self) -> None:
        self.assertEqual(normalize_reasoning("high"), "high")
        self.assertEqual(normalize_reasoning("unexpected"), "no_think")

    def test_all_hy3_workflows_build_dry_run_prompts(self) -> None:
        outputs = [
            triage_messages_with_hy3(MESSAGES, user_context="project lead"),
            extract_action_items_with_hy3(MESSAGES),
            draft_replies_with_hy3(MESSAGES, tone="friendly"),
            generate_inbox_digest_with_hy3(MESSAGES),
        ]

        self.assertTrue(all("[dry-run]" in output for output in outputs))
        self.assertIn("project lead", outputs[0])
        self.assertIn("friendly", outputs[2])
        self.assertIn("# Inbox Digest", outputs[3])

    def test_rejects_invalid_messages_json(self) -> None:
        with self.assertRaisesRegex(ValueError, "not valid JSON"):
            triage_messages_with_hy3("{not-json")

    def test_accepts_fenced_triage_json(self) -> None:
        output = draft_replies_with_hy3(
            MESSAGES,
            triage_json='```json\n{"messages":[{"id":"m1","reply_needed":true}]}\n```',
        )

        self.assertIn('"reply_needed": true', output)

    def test_live_call_requires_api_key(self) -> None:
        os.environ.pop("HY3_DRY_RUN", None)
        old_api_key = os.environ.pop("HY3_API_KEY", None)
        try:
            with self.assertRaisesRegex(RuntimeError, "HY3_API_KEY is required"):
                call_hy3("hello")
        finally:
            if old_api_key is not None:
                os.environ["HY3_API_KEY"] = old_api_key


if __name__ == "__main__":
    unittest.main()
