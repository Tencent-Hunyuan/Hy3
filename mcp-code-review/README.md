# Hy3 Code Review MCP Server

An MCP server that exposes Hy3 as a code review assistant for pull requests and local diffs.

This implementation targets the "code review" scenario from Hy3 issue #3. It is intentionally separate from the existing deep research assistant direction.

## Tools

| Tool | Purpose |
| --- | --- |
| `collect_git_diff` | Reads a local git diff from a repository, branch range, or staged changes. |
| `review_diff_with_hy3` | Sends a diff to Hy3 and returns actionable review findings grouped by severity. |
| `explain_review_finding` | Explains one finding with verification steps and the smallest reasonable fix. |
| `generate_review_report` | Converts raw findings into a clean Markdown review report. |

## Requirements

- Python 3.10+
- A Hy3 OpenAI-compatible API endpoint, usually served by vLLM or SGLang
- Any MCP client that supports stdio servers, such as Cursor, Cline, CodeBuddy, or WorkBuddy

## Install

```bash
cd mcp-code-review
pip install -e .
```

## Configuration

| Environment variable | Default | Description |
| --- | --- | --- |
| `HY3_API_BASE` | `http://127.0.0.1:8000/v1` | Hy3 OpenAI-compatible endpoint. |
| `HY3_API_KEY` | `EMPTY` | API key. Use `EMPTY` for a local vLLM or SGLang server that does not require auth. |
| `HY3_MODEL` | `hy3` | Served model name. |
| `HY3_DRY_RUN` | unset | Set to `1` to skip real Hy3 calls and preview prompts during local testing. |

No API key is hardcoded. Pass credentials through the MCP client environment.

## Cursor

Add this to `~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "hy3-code-review": {
      "command": "hy3-code-review-mcp",
      "env": {
        "HY3_API_BASE": "http://127.0.0.1:8000/v1",
        "HY3_API_KEY": "EMPTY",
        "HY3_MODEL": "hy3"
      }
    }
  }
}
```

Demo tool call:

```json
{
  "repo_path": "/path/to/repo",
  "base_ref": "main",
  "target_ref": "HEAD"
}
```

Then pass the returned diff to `review_diff_with_hy3`.

## Cline

Add this to the Cline MCP settings:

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

Demo workflow:

1. Call `collect_git_diff` with `{"repo_path": "/path/to/repo", "staged": true}`.
2. Call `review_diff_with_hy3` with the collected diff and a short project context.
3. Call `generate_review_report` with the findings returned by Hy3.

## CodeBuddy / WorkBuddy

Project-level config example:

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

Example CLI form:

```bash
codebuddy mcp add hy3-code-review --command "hy3-code-review-mcp" \
  --env HY3_API_BASE=http://127.0.0.1:8000/v1 \
  --env HY3_API_KEY=EMPTY \
  --env HY3_MODEL=hy3
```

## Local Smoke Test

Use dry-run mode when Hy3 is not deployed:

```bash
HY3_DRY_RUN=1 hy3-code-review-mcp
```

The MCP server starts in stdio mode and waits for a client. Unit tests can be run without a live Hy3 endpoint:

```bash
python -m unittest discover -s tests
```

Run a protocol-level smoke test that starts the stdio MCP server, lists tools, and calls two tools through an MCP client:

```bash
python examples/protocol_smoke_test.py
```

The server is also compatible with the official MCP development CLI after installing `mcp[cli]`:

```bash
mcp run src/hy3_code_review_mcp/server.py
mcp dev src/hy3_code_review_mcp/server.py --with-editable .
```

For client-specific validation notes, see [CLIENT_VERIFICATION.md](./CLIENT_VERIFICATION.md).

## Expected Review Flow

1. `collect_git_diff` reads the PR or staged diff.
2. `review_diff_with_hy3` identifies concrete defects, risks, and missing tests.
3. `explain_review_finding` expands any unclear finding for the author.
4. `generate_review_report` produces a final report suitable for a PR comment.

## License

Apache 2.0. See the repository root license.
