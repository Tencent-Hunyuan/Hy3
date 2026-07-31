# Hy3 AccessLens MCP

[中文文档](README_CN.md)

Hy3 AccessLens is an evidence-first accessibility review MCP server for local HTML,
JSX, TSX, Vue, and Svelte source files. It combines deterministic checks with Hy3
reasoning to turn a source file into a bounded review workflow:

```text
scan source -> prioritize user impact with Hy3 -> plan fixes with Hy3 -> compare candidate
```

The server is read-only. It never edits source files, never executes inspected code,
and never treats model output as proof of WCAG conformance.

## Why this server

General-purpose code review tools often mix observable defects, guesses, and proposed
changes in one answer. AccessLens keeps these responsibilities separate:

- deterministic findings carry stable IDs, source lines, snippets, severity, and WCAG
  references;
- Hy3 may explain impact and propose a repair plan, but it cannot invent or remove a
  static finding ID;
- a final deterministic comparison reports what changed between the original and a
  candidate file;
- filesystem allowlists, size limits, suffix checks, UTF-8 validation, and symlink
  rejection constrain what a client can read.

## Tools

| Tool | Hy3 required | Purpose |
| --- | --- | --- |
| `accesslens_scan_file` | No | Run 13 deterministic static checks and return evidence-backed findings. |
| `accesslens_review_page` | Yes | Ask Hy3 to prioritize known findings and explain user impact. |
| `accesslens_plan_fixes` | Yes | Ask Hy3 for a read-only plan tied to selected current finding IDs. |
| `accesslens_compare_files` | No | Compare original and candidate files and report rule-level changes. |

All four tools are exposed through the official MCP Python SDK over local `stdio`.

## Requirements

- Python 3.10 or newer
- a local or hosted OpenAI-compatible Hy3 endpoint for the two reasoning tools
- CodeBuddy, Cursor, Codex, Cline, or another MCP client

## Install

From this directory, run one setup command:

```powershell
# Windows PowerShell
.\scripts\install.ps1
```

```bash
# macOS / Linux
./scripts/install.sh
```

The scripts create `.venv` and install the package and its locked major-version
dependency ranges. A normal pip install is also supported:

```bash
python -m pip install .
```

Copy `.env.example` values into your shell or MCP client configuration. Secrets must
stay in the environment; do not commit a real API key.

## Configuration

| Variable | Required | Default | Meaning |
| --- | --- | --- | --- |
| `ACCESSLENS_ALLOWED_ROOTS` | Yes in practice | current directory | Read allowlist. Separate multiple paths with `;` on Windows or `:` on POSIX. |
| `ACCESSLENS_MAX_FILE_BYTES` | No | `512000` | Maximum source file size. |
| `ACCESSLENS_MAX_FINDINGS` | No | `200` | Maximum findings returned; reports disclose truncation and the total count. |
| `ACCESSLENS_MAX_FINDING_IDS` | No | `50` | Maximum IDs accepted by one fix-plan request. |
| `HY3_API_KEY` | For reasoning tools | unset | Hy3 endpoint credential; local servers may use `EMPTY`. |
| `HY3_BASE_URL` | No | `http://127.0.0.1:8000/v1` | OpenAI-compatible endpoint. Non-local endpoints must use HTTPS. |
| `HY3_MODEL` | No | `hy3` | Model identifier exposed by the endpoint. |
| `HY3_REASONING_EFFORT` | No | `no_think` | `no_think`, `low`, or `high`. |
| `HY3_TIMEOUT_SECONDS` | No | `60` | Request timeout. |
| `HY3_MAX_RESPONSE_CHARS` | No | `100000` | Maximum model response size before rejection. |

Start the server directly:

```bash
python -m hy3_accesslens
```

The process speaks MCP on standard input/output, so an idle terminal is expected.

### CodeBuddy (project scope)

Copy `examples/clients/codebuddy.mcp.json` to `<frontend-project>/.mcp.json`, replace
the Python executable and allowed-root placeholders, and keep `HY3_API_KEY` in your
shell environment. CodeBuddy also accepts the same file explicitly:

```bash
codebuddy --mcp-config ./examples/clients/codebuddy.mcp.json --strict-mcp-config
```

After approving the project server, open `/mcp` or run:

```bash
codebuddy mcp list
```

Example agent request:

```text
Use accesslens_scan_file on /absolute/path/to/before.html. Then explain the first
three findings without claiming WCAG certification.
```

### Cursor

Copy `examples/clients/cursor.mcp.json` to `<frontend-project>/.cursor/mcp.json`,
replace the placeholders, and launch Cursor from an environment that already contains
`HY3_API_KEY`. Cursor Agent can inspect the connection with:

```bash
cursor-agent mcp list
cursor-agent mcp list-tools hy3-accesslens
```

### Codex

Merge `examples/clients/codex.config.toml` into a project `.codex/config.toml`, or add
the server from the CLI:

```bash
codex mcp add hy3-accesslens --env ACCESSLENS_ALLOWED_ROOTS=/absolute/path/to/frontend \
  --env HY3_API_KEY=YOUR_KEY -- python -m hy3_accesslens
```

## Reproducible demo

The repository includes an intentionally inaccessible page and a corrected candidate:

```bash
python scripts/stdio_smoke.py
python scripts/run_eval.py
```

The smoke command creates a real MCP subprocess, performs `initialize`, verifies each
tool's output schema, lists all four tools, and invokes `accesslens_scan_file`. The
tools return MCP `structuredContent` as well as compatible text content. The evaluation scans and compares
`examples/site/before.html` and `examples/site/after.html`. See
`evaluation/report.md` for the checked-in result and `docs/client-validation.md` for
the exact validation boundary.

## Static rule coverage

The deterministic layer currently checks:

- document language and title;
- missing image alternatives and form labels;
- unnamed buttons and links;
- heading-level jumps and positive `tabindex`;
- duplicate IDs and broken ARIA references;
- focusable elements hidden with `aria-hidden`;
- untitled iframes;
- missing static caption tracks (reported as a manual check).

These checks intentionally favor inspectable evidence over broad claims. Browser
state, CSS-derived visibility, keyboard behavior, contrast, dynamic DOM changes, and
screen-reader output still require manual or browser-based testing.

## Safety model

- only allowlisted roots are readable;
- symlinked paths, non-files, unsupported extensions, oversized files, and invalid
  UTF-8 are rejected before parsing;
- inspected source is never executed or written;
- source snippets are marked as untrusted data in Hy3 prompts;
- likely API keys and bearer tokens are redacted before prompts leave the process;
- Hy3 responses are schema-validated, retried once, and rejected if they reference an
  unknown finding ID;
- finding lists, fix-plan requests, and model response sizes have explicit bounds;
- non-local HTTP endpoints are rejected; remote Hy3 endpoints must use HTTPS.

## Development

```bash
python -m pip install -e ".[dev]"
python -m ruff check .
python -m pytest
python -m build
```

The test suite covers scanner contracts, framework-component handling, bounded output,
path boundaries, secret redaction, invalid Hy3 response recovery, finding-ID integrity,
severity-aware comparison behavior, output schemas, and a real MCP stdio round trip.

## Limitations

- Static parsing is best-effort for template syntax and does not render a browser DOM.
- Hy3 reasoning requires a separately deployed or hosted endpoint and is unavailable
  when `HY3_API_KEY` is unset.
- The tool assists accessibility review; it is not a certification engine and does not
  guarantee conformance with WCAG or local law.
- Client screenshots or recordings must come from an actual client session. Protocol
  tests and fixture-based Hy3 adapters are labeled as such and are not presented as
  live model evidence.

## License

Apache-2.0, matching the parent Hy3 repository.
