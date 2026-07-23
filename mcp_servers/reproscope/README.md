# Hy3 ReproScope MCP Server

Hy3 ReproScope is a local stdio MCP server for evidence-grounded paper reproduction audits. It combines Hy3 reasoning
with deterministic document loading, metric calculation, citation validation, fixed-rubric scoring,
Claim-Evidence-Result graphs, and Markdown report generation.

The project is developed for the Tencent Rhino-Bird 2026 issue, "Build an MCP Server powered by Hy3".

Chinese documentation: [README_CN.md](README_CN.md)

## What It Does

```mermaid
flowchart LR
    A[Paper PDF or text] --> B[Evidence loader]
    C[CSV, JSON, or logs] --> B
    B --> D[Hy3 claim and semantic analysis]
    D --> E[Local citation validation]
    D --> F[Local metric calculations]
    E --> G[Fixed six-dimension rubric]
    F --> G
    G --> H[Claim-Evidence-Result graph]
    H --> I[Deterministic Markdown report]
```

| Tool | Purpose | Hy3 call |
| --- | --- | --- |
| `reproscope_extract_claims` | Extract claims, settings, metrics, baselines, ablations, and missing details | Yes |
| `reproscope_compare_results` | Map paper metrics to reproduction columns and explain differences | Yes |
| `reproscope_score_paper` | Score reliability and experimental rigor with a fixed rubric | Yes |
| `reproscope_build_evidence_graph` | Build and validate a graph from the three analysis artifacts | No |
| `reproscope_render_report` | Render validated artifacts into a Markdown audit report | No |

Every Hy3 citation must use an exact `source_id` and line/page `locator` produced by the loader. Unknown citations are
removed with warnings, while accepted citations are enriched with a full source path, content hash, and exact location.
For CSV and tabular JSON/JSONL evidence, Python calculates the mean, sample standard deviation, sample count, absolute
delta, and relative delta. The language model never owns these aggregate numbers or the final weighted score.

Analysis artifacts preserve their complete source inventory. Optional prior artifacts are accepted only when their
SHA-256 source hashes match the files loaded for the current run, and report generation rejects unrelated claim,
comparison, or score artifacts.

The evidence graph connects claims, experiment settings, reported values, locally calculated reproduction values,
source artifacts, evidence gaps, and assessments. Graph relations, source references, upstream run IDs, and aggregate
coverage metrics are validated locally. The graph does not turn inferred or speculative statements into observations.

Absolute relative differences are classified with fixed thresholds: at most `0.5%` is `none`, at most `2%` is
`minor`, at most `5%` is `material`, and larger differences are `critical`. The signed delta and metric direction are
kept separately so the report does not equate every decrease with the same scientific meaning.

## Install

Python 3.11 or newer is required.

From this repository:

```bash
cd mcp_servers/reproscope
python -m venv .venv
# Windows
.venv\Scripts\python -m pip install -e ".[dev]"
# Linux/macOS
.venv/bin/python -m pip install -e ".[dev]"
```

After the package is published, the one-command installation will be:

```bash
python -m pip install hy3-reproscope-mcp
```

Start the stdio server with either command:

```bash
hy3-reproscope-mcp
python -m hy3_reproscope_mcp
```

The process writes no banner or ordinary logs to stdout because stdout is reserved for MCP messages.

## Tencent Cloud TokenHub

ReproScope uses the OpenAI-compatible Chat Completions interface. Tencent Cloud TokenHub users can configure:

```dotenv
HY3_API_PROVIDER=tokenhub
HY3_BASE_URL=https://tokenhub.tencentmaas.com/v1
HY3_API_KEY=replace-with-your-private-key
HY3_MODEL=hy3-preview
HY3_REASONING_EFFORT=high
HY3_MAX_TOKENS=16000
```

Available Tencent Cloud base URLs depend on the purchased service:

| Service | Base URL |
| --- | --- |
| TokenHub, Guangzhou | `https://tokenhub.tencentmaas.com/v1` |
| TokenHub International, Singapore | `https://tokenhub-intl.tencentmaas.com/v1` |
| Token Plan | `https://api.lkeap.cloud.tencent.com/plan/v3` |

Use the endpoint and model authorized for your account. TokenHub supports `hy3` and `hy3-preview`; availability can
vary by service. See the [Tencent Cloud Hy3 API documentation](https://cloud.tencent.com/document/product/1823/132252).

`HY3_API_PROVIDER=auto` detects known Tencent Cloud hosts. For TokenHub, `reasoning_effort` is sent at the top level;
for a self-hosted Hy3 endpoint it is sent in `chat_template_kwargs`. With `no_think`, TokenHub receives no
`reasoning_effort` field.

## Configuration

Configuration is read from environment variables only. `.env` files are not loaded automatically.

| Variable | Default | Purpose |
| --- | --- | --- |
| `HY3_BASE_URL` | `http://127.0.0.1:8000/v1` | OpenAI-compatible API base URL |
| `HY3_API_KEY` | none | API key; use `EMPTY` explicitly for an unauthenticated local endpoint |
| `HY3_MODEL` | `hy3` | Served model name |
| `HY3_API_PROVIDER` | `auto` | `auto`, `tokenhub`, or `self_hosted` |
| `HY3_REASONING_EFFORT` | `high` | `no_think`, `low`, or `high` |
| `HY3_MAX_TOKENS` | `16000` | Maximum completion tokens |
| `HY3_TEMPERATURE` | `0.9` | Sampling temperature |
| `HY3_TOP_P` | `1.0` | Nucleus sampling value |
| `HY3_TIMEOUT_SECONDS` | `120` | Request timeout |
| `HY3_MAX_RETRIES` | `2` | OpenAI SDK retry limit |
| `REPROSCOPE_ALLOWED_ROOTS` | current directory | Readable input roots; use `;` on Windows and `:` on Linux/macOS |
| `REPROSCOPE_WORKSPACE` | `.hy3-reproscope` | JSON and Markdown artifact directory |
| `REPROSCOPE_MAX_FILE_MB` | `50` | Per-file size limit |
| `REPROSCOPE_MAX_SOURCE_CHARS` | `24000` | Per-source prompt limit |
| `REPROSCOPE_MAX_TOTAL_CHARS` | `120000` | Combined prompt limit |

Supported inputs are PDF, Markdown, UTF-8 text, CSV, JSON, JSONL, YAML, and log files. Image-only PDFs return an
actionable OCR error.

## MCP Client Configuration

The committed [.mcp.json](.mcp.json) is a portable project example. Install the package in the Python environment used
by the client, paste the `mcpServers` object, then replace the endpoint, key, and allowed root in the private client
configuration.

On Windows, an absolute interpreter path is the most reliable launch command:

```json
{
  "command": "C:/absolute/path/to/mcp_servers/reproscope/.venv/Scripts/python.exe",
  "args": ["-m", "hy3_reproscope_mcp"]
}
```

This avoids a `Connection closed` error when `hy3-reproscope-mcp` is not on the GUI client's `PATH`.

### CodeBuddy / WorkBuddy

1. Open Settings, select MCP, and add a project MCP server.
2. Paste the `hy3-reproscope` entry from `.mcp.json`.
3. Put the real `HY3_API_KEY` only in the private client configuration.
4. Prefer an absolute Python path and an absolute `REPROSCOPE_ALLOWED_ROOTS` path on Windows.
5. Select **Try to Run**. Five ReproScope tools should be listed before any API call is made.

WorkBuddy uses the same standard `mcpServers` stdio object.

### Cursor / Cline

For Cursor, place the same object in `.cursor/mcp.json`. For Cline, paste it into the MCP Settings JSON. Restart the
client after changing the interpreter or environment. The acceptance procedure is in
[docs/ACCEPTANCE.md](docs/ACCEPTANCE.md).

## End-to-End Demo

Synthetic inputs are provided under `examples/`. Set `REPROSCOPE_ALLOWED_ROOTS` to this package directory and run the
following calls in order.

```text
Call reproscope_extract_claims with
paper_paths=["examples/sample_paper.md"] and
focus="primary metrics, baselines, ablations, and missing reproduction details".
```

```text
Call reproscope_compare_results with
paper_paths=["examples/sample_paper.md"],
reproduction_paths=["examples/sample_results.csv", "examples/sample_train.log"], and
metric_hints=["accuracy", "latency_ms"].
```

```text
Call reproscope_score_paper with the same paper_paths and reproduction_paths. Also pass the returned
extract_claims.json as claims_artifact_path and compare_results.json as comparison_artifact_path. Set
rubric_focus=["baseline fairness", "statistical reporting", "implementation transparency"].
```

Copy each returned `artifacts[0].relative_path`, then run:

```text
Call reproscope_build_evidence_graph with the extract_claims, compare_results, and reliability_score artifact paths.
```

Finally run:

```text
Call reproscope_render_report with the extract_claims, compare_results, and reliability_score artifact paths.
Optionally pass the returned evidence_graph.json as evidence_graph_artifact_path.
Use title="Synthetic Reproduction Study Reliability Audit".
```

The final artifact is written to `.hy3-reproscope/report_<id>/reproscope_report.md`. A recording checklist is provided
in [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md).

## Fixed Reliability Rubric

| Dimension | Weight |
| --- | ---: |
| Reproduction result agreement | 30% |
| Experiment setup transparency | 20% |
| Baseline fairness | 15% |
| Ablation quality | 15% |
| Statistical reporting | 10% |
| Data and implementation availability | 10% |

`rubric_focus` changes explanation emphasis, never weights. A dimension without enough evidence is marked
`insufficient_evidence` and excluded from the weighted mean instead of being treated as zero. `rubric_coverage` reports
how much of the fixed rubric was actually scored; coverage below `0.5` yields no overall score. With no independent
reproduction evidence, the assessment scope is `paper_only`, reproduction agreement is not assessed, conclusion
confidence is capped at `0.5`, and the final band cannot be `strong`.

## Development Verification

```bash
ruff check src tests
ruff format --check src tests
pytest
python -m build
```

The repository workflow `.github/workflows/reproscope-ci.yml` runs linting, formatting, tests, and package builds on
Python 3.11, 3.12, and 3.13. The Python 3.13 job also installs the built wheel in an isolated environment. CI does not
use Hy3 credentials and does not replace the live API and two-client checks documented in `docs/ACCEPTANCE.md`.

The tests cover configuration, TokenHub/self-hosted request shapes, safe paths, document loaders, evidence locators and
lineage, strict models, deterministic CSV/JSON/JSONL metrics, unknown-aware scoring, evidence-graph validation, report
rendering, in-memory MCP initialization, and real stdio initialization.

A sanitized current-code TokenHub run of the complete five-tool workflow is recorded in
[docs/LIVE_VALIDATION_CN.md](docs/LIVE_VALIDATION_CN.md). The second GUI-client check and final demo recording remain
separate Ready-PR requirements.

## Safety and Scope

- Input paths must remain under `REPROSCOPE_ALLOWED_ROOTS`; report inputs must remain under `REPROSCOPE_WORKSPACE`.
- Document text is untrusted evidence, not model instructions.
- Source excerpts and deterministic summaries are sent to the configured Hy3 API. Do not submit confidential papers or
  results to a remote endpoint unless its data policy is acceptable.
- Hy3 output is strictly schema-validated, with at most one bounded JSON repair request.
- The score measures how strongly supplied evidence supports reproducibility and experimental rigor. It does not decide
  whether a paper is true, fraudulent, novel, or worthy of acceptance.

## License

Apache License 2.0. See [LICENSE](LICENSE).
