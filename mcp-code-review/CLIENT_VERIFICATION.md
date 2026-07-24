# Client Verification

This document records reproducible verification steps for the Hy3 code review MCP server.

## Automated verification

These checks do not require a live Hy3 deployment because they use `HY3_DRY_RUN=1`.

### MCP Python Client

`examples/protocol_smoke_test.py` starts the stdio MCP server with the MCP Python client, initializes the session, lists tools, and calls two tools.

```bash
cd mcp-code-review
python examples/protocol_smoke_test.py
```

Expected output:

```text
protocol=2025-11-25
tools=collect_git_diff,review_diff_with_hy3,explain_review_finding,generate_review_report
collect_git_diff=ok
review_diff_with_hy3=ok
```

### Official MCP CLI

Install the CLI extras first:

```bash
pip install "mcp[cli]"
```

Run the server through the official MCP CLI:

```bash
mcp run src/hy3_code_review_mcp/server.py
```

For interactive inspection:

```bash
mcp dev src/hy3_code_review_mcp/server.py --with-editable .
```

## Cursor

Add the server to `~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "hy3-code-review": {
      "command": "hy3-code-review-mcp",
      "args": [],
      "env": {
        "HY3_API_BASE": "http://127.0.0.1:8000/v1",
        "HY3_API_KEY": "EMPTY",
        "HY3_MODEL": "hy3"
      }
    }
  }
}
```

Demo call:

1. Open a repository in Cursor.
2. Ask the agent to call `collect_git_diff` with `{"repo_path": "/path/to/repo", "staged": true}`.
3. Pass the returned diff to `review_diff_with_hy3`.

## Cline

Add this server in Cline MCP settings:

```json
{
  "mcpServers": {
    "hy3-code-review": {
      "command": "hy3-code-review-mcp",
      "args": [],
      "env": {
        "HY3_API_BASE": "http://127.0.0.1:8000/v1",
        "HY3_API_KEY": "EMPTY",
        "HY3_MODEL": "hy3"
      }
    }
  }
}
```

Demo call:

1. Call `collect_git_diff`.
2. Call `review_diff_with_hy3`.
3. Call `generate_review_report`.

## CodeBuddy / WorkBuddy

Project-level MCP config:

```json
{
  "mcpServers": {
    "hy3-code-review": {
      "command": "hy3-code-review-mcp",
      "args": [],
      "env": {
        "HY3_API_BASE": "http://127.0.0.1:8000/v1",
        "HY3_API_KEY": "EMPTY",
        "HY3_MODEL": "hy3"
      }
    }
  }
}
```

CLI form:

```bash
codebuddy mcp add hy3-code-review --command "hy3-code-review-mcp" \
  --env HY3_API_BASE=http://127.0.0.1:8000/v1 \
  --env HY3_API_KEY=EMPTY \
  --env HY3_MODEL=hy3
```

