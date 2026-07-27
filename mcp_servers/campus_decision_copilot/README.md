# Hy3 Campus Decision Copilot

[中文说明](README_CN.md)

**A privacy-preserving, evidence-grounded, deterministically verified campus decision MCP Server powered by Hy3.** It helps students interpret campus policy, analyze academic status, compare competitions, and produce weekly plans that do not conflict with classes or sleep.

This is not a free-form campus chatbot. Deterministic calculations, source allowlists, strict schemas, and schedule constraints remain under local program control. Hy3 performs the core semantic reasoning and explains trade-offs without being allowed to overwrite verified facts.

![Native MCP demo in Cursor and CodeBuddy](assets/demo.gif)

This 60-second fixture-mode client demo shows five-tool discovery, a successful academic analysis, and a path-traversal rejection. Fixtures demonstrate protocol and deterministic behavior only; live Hy3 evidence is recorded separately.

## Quick Start

Run from a full, immutable Git commit without cloning the repository:

```bash
uvx --from "git+https://github.com/zhouwu97/Hy3.git@2b7b726b5b11ea4c5d43e5590f5a05b4c7a69c4e#subdirectory=mcp_servers/campus_decision_copilot" hy3-campus-decision-mcp --version
```

Run an offline end-to-end MCP self-check. This starts a real stdio child process, performs `initialize` and `tools/list`, then calls all four core tools:

```bash
uvx --from "git+https://github.com/zhouwu97/Hy3.git@2b7b726b5b11ea4c5d43e5590f5a05b4c7a69c4e#subdirectory=mcp_servers/campus_decision_copilot" hy3-campus-decision-mcp --selfcheck
```

Expected summary:

```json
{"status":"ok","server":"Hy3 Campus Decision Copilot","tool_count":5}
```

The self-check uses public fixtures bundled in the wheel and requires no API key. Live mode receives the Hy3 endpoint and API key only through environment variables.

## Campus Decision Loop

```text
Evidence-grounded policy explanation
                 ↓
Deterministic academic status calculation
                 ↓
Four-dimensional competition comparison
                 ↓
Constraint-safe weekly planning
                 ↓
Post-generation hard-constraint validation
```

A representative request is: "I am a second-year student with one failed course and only 12 hours this week. Which competition fits me better, and how should I plan the week?"

The server does not ask Hy3 to calculate credits or invent time blocks. It computes failed courses and gaps locally, separates school recognition from personal fit, generates legal time blocks, and rejects any final plan that violates a hard constraint.

## MCP Tools

| Tool | Purpose | Deterministic guardrail |
| --- | --- | --- |
| `hy3_campus_status` | Report redacted runtime and contract status | Never exposes keys, absolute paths, or environment dumps |
| `answer_campus_question` | Explain policy from a local evidence bundle | Only retrieved source IDs are accepted; insufficient evidence fails closed |
| `compare_competitions` | Compare 2-5 competitions | Keeps recognition, human evaluation, student fit, and evidence quality separate |
| `analyze_academic_snapshot` | Analyze a de-identified academic snapshot | Credits, failed courses, gaps, and completeness are computed locally |
| `plan_student_week` | Build a weekly action plan | Protects fixed events, sleep, minimum blocks, and daily limits |

Fixture and live modes expose all five tools. Disabled mode exposes only the status tool.

## Reproducible Evaluation

Thirty deterministic guardrail cases and five full MCP protocol cases are executed from source and checked in CI:

| Objective metric | Result |
| --- | ---: |
| Academic deterministic cases | 10 / 10 passed |
| Weekly-plan hard-constraint violations | 0 |
| Competition dimension-separation cases | 5 / 5 passed |
| Path and sensitive-field safety rejections | 5 / 5 passed |
| Deterministic guardrail total | 30 / 30 passed |
| Full MCP protocol cases | 5 / 5 passed |

- [Method and reproduction](evaluation/README.md)
- [Cases](evaluation/cases.json)
- [Machine-readable results](evaluation/results.json)
- [MCP protocol machine-readable results](evaluation/mcp-results.json)
- [Redacted live Hy3 verification](assets/live-verification.md)

The benchmark reports only objectively checkable properties. Fixture outputs are not presented as live-model quality, and no direct-model comparison is published without matched prompts and human labels.

## Client Configuration

Ready-to-copy project configurations are included for:

- [Cursor](clients/cursor.mcp.json)
- [CodeBuddy](clients/codebuddy.mcp.json)
- [Native Cursor and CodeBuddy verification](assets/client-verification.md)

Both use `uvx`, require no local repository path, and default to fixture mode. A runnable tool-call prompt is:

```text
List the tools from hy3-campus-decision, then call analyze_academic_snapshot
with snapshot_path set to academic/safe_snapshot.json.
```

For live use, set `HY3_MODE=live`, `HY3_API_BASE`, `HY3_API_KEY`, and `HY3_MODEL` in the client's protected environment. Never commit a real key.

## Why Hy3 Is Core

| Local deterministic layer | Hy3 reasoning layer |
| --- | --- |
| Calculate credits, failures, gaps, and completeness | Explain risks and prioritize actions |
| Retrieve and allowlist campus policy evidence | Synthesize policy meaning within supplied evidence |
| Separate competition comparison dimensions | Explain trade-offs under the student's constraints |
| Generate and validate legal time blocks | Organize an actionable weekly strategy |

Live verification was performed with fixtures disabled and covered all four core tools, strict output schemas, source-ID validation, and the Go-to-Python stdio contract. Sensitive endpoint and credential values are intentionally omitted from the record.

## Production-Integrated Architecture

```mermaid
flowchart LR
    U["SYLUlive Flutter App"] --> G["Go AI Runtime"]
    G --> P["Authorization and data minimization"]
    P -->|"stdio + schema digest verification"| M["Campus Decision MCP"]
    M --> D["Deterministic calculation and validation"]
    M -->|"Core semantic reasoning"| H["Hy3 API"]
    C["Cursor / CodeBuddy"] --> M
```

The MCP process never connects to the SYLUlive production database, student account system, or academic portal. The Go service enforces authorization and sends only the minimum structured data needed for one tool call. See the [SYLUlive integration branch](https://github.com/zhouwu97/SYLUlive/tree/rhinobird/hy3-mcp-integration).

## Safety Evidence

| Attack or failure | Stable outcome |
| --- | --- |
| `../../secret.env` | `path_traversal_rejected` |
| Absolute path or symlink escape | Rejected outside the configured workspace |
| Fabricated source ID | `hy3_source_reference_invalid` |
| Extra model fields or invalid schema | `hy3_schema_invalid` |
| Modified policy bundle or intent contract | `policy_bundle_integrity_failed` |
| Hy3 timeout | `hy3_timeout`, without unsafe retry |
| Course, sleep, or daily-limit conflict | `plan_validation_failed` |
| Name, student ID, cookie, or token in academic input | `sensitive_field_rejected` |

## Development

Requirements: Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --frozen
uv run ruff format --check .
uv run ruff check .
uv run pytest -q
uv run python evaluation/run_evaluation.py --check
uv run python scripts/sdk_stdio_client.py --check
uv run hy3-campus-decision-mcp --selfcheck
uv build
uv run python scripts/verify_distribution.py
```

CI runs the suite on Ubuntu and Windows with Python 3.11 and 3.12. Distribution verification installs the wheel into a fresh temporary environment and runs outside the source directory.

## License

[Apache-2.0](../../LICENSE)
