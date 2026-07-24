from __future__ import annotations

import os
from pathlib import Path

from hy3_message_assistant_mcp.core import (
    draft_replies_with_hy3,
    extract_action_items_with_hy3,
    generate_inbox_digest_with_hy3,
    triage_messages_with_hy3,
)
from hy3_message_assistant_mcp.loaders import load_messages


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    sample = root / "examples" / "sample_messages.json"
    os.environ.setdefault("MESSAGE_ASSISTANT_ALLOWED_ROOTS", str(root))
    os.environ.setdefault("HY3_DRY_RUN", "1")

    messages = load_messages(str(sample))
    outputs = [
        ("triage", triage_messages_with_hy3(messages, user_context="Project lead preparing an MCP demo.")),
        ("actions", extract_action_items_with_hy3(messages)),
        ("drafts", draft_replies_with_hy3(messages, tone="friendly and concise")),
        ("digest", generate_inbox_digest_with_hy3(messages)),
    ]

    for name, output in outputs:
        print(f"\n=== {name} ===\n")
        print(output)


if __name__ == "__main__":
    main()
