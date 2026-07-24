# Hy3 Email & Message Assistant MCP Server

[中文说明](./README_CN.md)

A local stdio MCP server that uses Hy3 to turn email and message files into a prioritized inbox, explicit action items, safe reply drafts, and a concise digest.

The server only reads paths explicitly allowed by the user. It never sends, deletes, or modifies messages.

## Workflow

```text
local files -> load_messages -> Hy3 triage
                                  |-> action items
                                  |-> reply drafts
                                  `-> inbox digest
```

## Tools

| Tool | Purpose |
| --- | --- |
| `load_messages` | Read `.eml`, `.json`, `.jsonl`, `.txt`, or `.md` files into normalized JSON. |
| `triage_messages_with_hy3` | Classify messages, assign priority, identify reply needs, and preserve explicit deadlines. |
| `extract_action_items_with_hy3` | Extract tasks, owners, deadlines, waiting states, and unresolved questions. |
| `draft_replies_with_hy3` | Draft replies without sending them and flag details that need confirmation. |
| `generate_inbox_digest_with_hy3` | Create a Markdown digest organized by urgency and next action. |

Every tool has a typed MCP input schema with parameter descriptions. The Hy3 tools support `no_think`, `low`, and `high` reasoning modes.

## Requirements

- Python 3.10+
- A Hy3 OpenAI-compatible endpoint
- Cursor, CodeBuddy, or another MCP client with stdio support

## One-command install

From this directory:

```bash
./scripts/install.sh
```

The executable is created at:

```text
.venv/bin/hy3-message-assistant-mcp
```

You can also install without the script:

```bash
python3 -m venv .venv
.venv/bin/pip install .
```

## Environment

Copy the variable names from [`.env.example`](./.env.example) into your MCP client configuration or shell environment.

| Variable | Required | Description |
| --- | --- | --- |
| `HY3_API_KEY` | Yes | API credential. Use `EMPTY` only for a local endpoint that does not require authentication. |
| `HY3_API_BASE` | No | OpenAI-compatible endpoint. Defaults to `http://127.0.0.1:8000/v1`. |
| `HY3_MODEL` | No | Served model name. Defaults to `hy3`. |
| `MESSAGE_ASSISTANT_ALLOWED_ROOTS` | Recommended | Allowed input roots, separated by the operating system path separator. Defaults to the server working directory. |
| `HY3_DRY_RUN` | No | Set to `1` to preview prompts without calling Hy3. |
| `HY3_TIMEOUT_SECONDS` | No | API timeout. Defaults to 120 seconds. |
| `HY3_MAX_PROMPT_CHARS` | No | Maximum prompt size. Defaults to 120000 characters. |

No real API key is stored in the repository.

## Input formats

### JSON

Use either a message list or an object containing `messages`:

```json
{
  "messages": [
    {
      "id": "msg-001",
      "channel": "email",
      "sender": "sender@example.com",
      "recipients": ["me@example.com"],
      "subject": "Confirm the demo",
      "timestamp": "2026-07-25T09:00:00+08:00",
      "body": "Please confirm by noon."
    }
  ]
}
```

JSONL uses one message object per line. EML uses the standard email format. TXT and Markdown files are treated as one message each.

## Cursor

Cursor project-level MCP configuration lives at `.cursor/mcp.json`. Start from [the provided example](./configs/cursor.project.mcp.json), replace the absolute executable and allowed-root paths, and set `HY3_API_KEY` in the local Cursor configuration.

Dry-run demo request:

```text
Use hy3-message-assistant.load_messages to read
/absolute/path/to/Hy3/mcp-message-assistant/examples/sample_messages.json.
Then pass the returned JSON to triage_messages_with_hy3 with
user_context="Project lead preparing an MCP demo".
Do not use the terminal or write a script.
```

## CodeBuddy

CodeBuddy project configuration lives at `<project root>/.mcp.json`. Copy [the provided project example](./configs/codebuddy.project.mcp.json) to that location, then export the local values before starting CodeBuddy:

```bash
export HY3_API_KEY=EMPTY
export MESSAGE_ASSISTANT_ALLOWED_ROOTS=/absolute/path/to/Hy3/mcp-message-assistant/examples
codebuddy --settings '{"enableAllProjectMcpServers":true}' \
  -p "Use hy3-message-assistant to load examples/sample_messages.json and triage the inbox."
```

The equivalent project-scoped CLI registration is:

```bash
codebuddy mcp add-json --scope project hy3-message-assistant \
  '{"type":"stdio","command":"./mcp-message-assistant/.venv/bin/hy3-message-assistant-mcp","args":[],"env":{"HY3_API_BASE":"http://127.0.0.1:8000/v1","HY3_API_KEY":"EMPTY","HY3_MODEL":"hy3","MESSAGE_ASSISTANT_ALLOWED_ROOTS":"."}}'
```

Use environment expansion in the committed `.mcp.json`; the literal `EMPTY` above is only for a local no-auth Hy3 endpoint.

## Demo and verification

Run all tests:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Run the local workflow without a live model:

```bash
HY3_DRY_RUN=1 .venv/bin/python examples/demo_workflow.py
```

Start the stdio server, list all tools, load the sample inbox, and call all four Hy3 tools through an MCP client:

```bash
.venv/bin/python examples/protocol_smoke_test.py
```

Expected summary:

```text
tools=draft_replies_with_hy3,extract_action_items_with_hy3,generate_inbox_digest_with_hy3,load_messages,triage_messages_with_hy3
load_messages=ok
hy3_tools=ok
```

## Privacy and safety

- Message content is sent to the configured Hy3 endpoint. Use a trusted endpoint for private data.
- `MESSAGE_ASSISTANT_ALLOWED_ROOTS` limits which local paths can be read.
- The server does not connect to IMAP, Gmail, chat platforms, or sending APIs.
- Reply output is always a draft. The user remains responsible for verification and sending.
- The prompts explicitly prohibit invented deadlines, commitments, approvals, prices, or claims that a message was sent.

## Limitations

- Attachments are not parsed.
- HTML email is converted to plain text; complex layouts may lose structure.
- Large bodies and prompts are truncated at configured limits.
- Hy3 output quality depends on the deployed model and endpoint.
- The current implementation reads exported or local message files rather than a live mailbox.

## Troubleshooting

- **Path rejected:** add the parent directory to `MESSAGE_ASSISTANT_ALLOWED_ROOTS`.
- **Missing API key:** set `HY3_API_KEY`; use `EMPTY` only for a local no-auth endpoint.
- **502 or connection error:** verify that the Hy3 endpoint is running and `HY3_API_BASE` is correct.
- **Client cannot start the server:** use an absolute executable path and run the protocol smoke test first.
- **Need to test without Hy3:** set `HY3_DRY_RUN=1`.

## License

Apache 2.0. See the repository root license.
