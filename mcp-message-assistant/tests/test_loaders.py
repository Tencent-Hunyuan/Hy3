import json
import os
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from hy3_message_assistant_mcp.loaders import load_messages  # noqa: E402


class LoaderTests(unittest.TestCase):
    def setUp(self) -> None:
        self.old_allowed_roots = os.environ.get("MESSAGE_ASSISTANT_ALLOWED_ROOTS")

    def tearDown(self) -> None:
        if self.old_allowed_roots is None:
            os.environ.pop("MESSAGE_ASSISTANT_ALLOWED_ROOTS", None)
        else:
            os.environ["MESSAGE_ASSISTANT_ALLOWED_ROOTS"] = self.old_allowed_roots

    def test_load_json_messages(self) -> None:
        os.environ["MESSAGE_ASSISTANT_ALLOWED_ROOTS"] = str(ROOT)
        result = json.loads(load_messages(str(ROOT / "examples" / "sample_messages.json")))

        self.assertEqual(result["message_count"], 5)
        self.assertEqual(result["messages"][0]["id"], "msg-001")
        self.assertEqual(result["messages"][0]["channel"], "email")

    def test_load_eml_message(self) -> None:
        os.environ["MESSAGE_ASSISTANT_ALLOWED_ROOTS"] = str(ROOT)
        result = json.loads(load_messages(str(ROOT / "examples" / "sample_email.eml")))

        self.assertEqual(result["message_count"], 1)
        self.assertEqual(result["messages"][0]["channel"], "email")
        self.assertIn("Monday MCP demo", result["messages"][0]["subject"])
        self.assertIn("reply before noon", result["messages"][0]["body"])

    def test_directory_scan_honors_limit_and_truncates_body(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            os.environ["MESSAGE_ASSISTANT_ALLOWED_ROOTS"] = str(root)
            (root / "a.txt").write_text("a" * 300, encoding="utf-8")
            (root / "b.md").write_text("b" * 300, encoding="utf-8")

            result = json.loads(load_messages(str(root), max_messages=1, max_body_chars=200))

        self.assertEqual(result["message_count"], 1)
        self.assertEqual(result["truncated_bodies"], 1)
        self.assertTrue(result["messages"][0]["body_truncated"])

    def test_rejects_path_outside_allowed_roots(self) -> None:
        with tempfile.TemporaryDirectory() as allowed, tempfile.TemporaryDirectory() as outside:
            os.environ["MESSAGE_ASSISTANT_ALLOWED_ROOTS"] = allowed
            path = Path(outside) / "message.txt"
            path.write_text("secret", encoding="utf-8")

            with self.assertRaises(PermissionError):
                load_messages(str(path))


if __name__ == "__main__":
    unittest.main()
