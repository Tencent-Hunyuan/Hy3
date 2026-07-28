# Hy3 ReproScope MCP Server

Hy3 ReproScope is an MCP server for reviewing paper reproduction results. Give it a paper, reproduced results, and training logs; it extracts empirical claims, compares reported and reproduced results, assesses the completeness of the available evidence, and produces a source-linked Markdown report.

The server runs locally over stdio and works with MCP clients such as CodeBuddy, WorkBuddy, Cursor, and Cline.

This project is developed for the Tencent Rhino-Bird 2026 "Build an MCP Server powered by Hy3" practical issue.

English | [简体中文](README_CN.md)

## Features

- **Extract empirical claims**: identify metrics, datasets, experimental settings, baselines, ablations, and missing details.
- **Compare reproduction results**: map paper metrics to CSV, JSON, or JSONL columns, recalculate statistics, and check common experiment settings locally.
- **Assess reproduction reliability**: evaluate six dimensions covering result agreement, setup transparency, baselines, ablations, statistical reporting, and implementation availability.
- **Preserve review evidence**: retain source files, page or line locators, content hashes, and artifact lineage.
- **Generate review reports**: produce structured JSON, an evidence graph, and a Markdown report for inspection or further processing.

## How It Works

```mermaid
flowchart LR
    A["Paper and supplements"] --> B["Extract claims"]
    C["Results and training logs"] --> D["Compare results"]
    B --> D
    B --> E["Reliability score"]
    D --> E
    B --> F["Evidence graph"]
    D --> F
    E --> F
    F --> G["Markdown report"]
```

Hy3 handles semantic understanding, metric mapping, and difference interpretation. Local Python code handles file parsing, statistical calculations, common experiment-setting checks, citation validation, fixed-weight scoring, and report generation. Model output cannot override locally recalculated statistics or deterministic setting matches.

## MCP Tools

| Tool | Key inputs | Output |
| --- | --- | --- |
| `reproscope_extract_claims` | Paper paths and analysis focus | Empirical claims, settings, and missing details |
| `reproscope_compare_results` | Paper paths, reproduction results, metric hints, optional group filters, and a claim artifact | Metric mappings, recalculated results, differences, and claim relations |
| `reproscope_score_paper` | Paper and reproduction materials, with optional group filters and prior artifacts | Six-dimension assessment and evidence coverage |
| `reproscope_build_evidence_graph` | Claim, comparison, and score artifacts | Validated evidence graph |
| `reproscope_render_report` | Prior artifacts and report title | Markdown report and JSON manifest |

Call the tools in the order shown above. The first three use Hy3; the final two run entirely in local code.

## Quick Start

Prerequisites:

- Python 3.11 or later
- A working Hy3 API key or self-hosted Hy3 endpoint
- An MCP client with stdio support

### 1. Install

```bash
cd mcp_servers/reproscope
python -m venv .venv
```

Windows:

```powershell
.\.venv\Scripts\python.exe -m pip install -e .
```

Linux / macOS:

```bash
./.venv/bin/python -m pip install -e .
```

The project is currently in Alpha and has not yet been published to PyPI, so the development version must be installed from source.

### 2. Add the Server to an MCP Client

The following example uses [Tencent Cloud TokenHub](https://cloud.tencent.com/document/product/1823/132252). Replace the paths and API key with local values:

```json
{
  "mcpServers": {
    "hy3-reproscope": {
      "type": "stdio",
      "command": "C:/path/to/Hy3/mcp_servers/reproscope/.venv/Scripts/python.exe",
      "args": ["-m", "hy3_reproscope_mcp"],
      "env": {
        "HY3_API_PROVIDER": "tokenhub",
        "HY3_BASE_URL": "https://tokenhub.tencentmaas.com/v1",
        "HY3_API_KEY": "YOUR_HY3_API_KEY",
        "HY3_MODEL": "hy3",
        "HY3_REASONING_EFFORT": "high",
        "HY3_MAX_TOKENS": "16000",
        "HY3_TIMEOUT_SECONDS": "300",
        "REPROSCOPE_ALLOWED_ROOTS": "C:/path/to/Hy3/mcp_servers/reproscope",
        "REPROSCOPE_WORKSPACE": "C:/path/to/Hy3/mcp_servers/reproscope/.hy3-reproscope"
      }
    }
  }
}
```

Use the model name enabled for your account. For a self-hosted OpenAI-compatible endpoint, replace `HY3_BASE_URL`, `HY3_MODEL`, and `HY3_API_KEY`.

The repository [.mcp.json](.mcp.json) contains an editable configuration template. Replace its paths, API key, and model name before use.

For CodeBuddy or WorkBuddy, add the configuration to the project-level MCP settings. Cursor and Cline can use the same stdio server object. For GUI clients, an absolute path to the virtual-environment Python executable is recommended; the Linux and macOS path ends in `.venv/bin/python`.

### 3. Run the Example

The `examples/` directory contains synthetic materials that do not represent a real paper:

- `sample_paper.md`: paper experiment description
- `sample_results.csv`: results from five reproduction runs
- `sample_train.log`: training configuration and one run log

Enter the following prompt in the MCP client:

```text
Use hy3-reproscope to analyze examples/sample_paper.md and compare it with
examples/sample_results.csv and examples/sample_train.log.
Extract the main empirical claims, calculate result differences, complete the
reliability assessment, and generate a Markdown report.
```

The sample paper reports an accuracy of `0.91`. The five local runs have a mean of `0.876`, an absolute delta of `-0.034`, and a relative delta of `-3.7363%`. Local Python code calculates these values; Hy3 explains the differences and evidence gaps.

## Inputs and Outputs

### Supported Files

| File types | Use |
| --- | --- |
| PDF, Markdown, TXT | Papers, supplements, and experiment descriptions |
| CSV, JSON, JSONL | Structured experiment results |
| YAML, YML, LOG | Configurations and training logs |

PDF files must contain extractable text. Scanned PDFs require OCR before use.

### Experiment Group Filters

When a CSV, JSON, or JSONL file contains multiple experiment groups, pass the same `group_filters` to comparison and scoring:

```json
{
  "dataset": "Dataset-A",
  "split": "test",
  "method": "ours"
}
```

Filtering runs locally before statistics are calculated. Value matching is case-insensitive, and common column aliases such as `dataset_name`, `data_split`, and `model_name` are supported. The server rejects missing filter columns and empty selections, and it still blocks aggregation if another group dimension remains mixed. When scoring reuses a comparison artifact, both calls must use exactly the same filters.

### Output Artifacts

Artifacts are stored under `.hy3-reproscope/` by default:

| Artifact | Contents |
| --- | --- |
| `extract_claims.json` | Empirical claims, settings, and missing details |
| `compare_results.json` | Metric mappings, recalculated results, and differences |
| `reliability_score.json` | Six-dimension assessment and evidence coverage |
| `evidence_graph.json` | Relationships among claims, evidence, results, and assessments |
| `reproscope_report.md` | Final review report |
| `report_manifest.json` | Report inputs, direct parents, and the Markdown file hash |
| `run_manifest.json` | Status history, sources, parents, outputs, and redacted errors for each tool call |

Each tool call creates a separate run directory. Successful calls return their primary artifacts plus
`run_manifest.json`; failed calls also preserve a failed manifest when the workspace remains writable. Unexpected
internal exception details are not copied into that manifest.

Current schema 1.10 JSON artifacts contain a canonical payload hash. Comparison, score, and graph artifacts also record each direct parent's role, run ID, path, and file hash; downstream tools verify those references before combining artifacts. The final report lists the upstream artifacts actually read and their hashes, while `report_manifest.json` records the same audit inventory and the Markdown file hash. Report and run manifests do not reference themselves, avoiding circular hashes. This detects accidental modification and same-source cross-run mixing, but it is not a digital signature or an identity guarantee.

## Reliability Rubric

| Dimension | Weight |
| --- | ---: |
| Reproduction result agreement | 30% |
| Experiment setup transparency | 20% |
| Baseline fairness | 15% |
| Ablation quality | 15% |
| Statistical reporting | 10% |
| Data and implementation availability | 10% |

Dimensions without enough evidence are not automatically scored as zero. If less than 50% of the rubric weight can be assessed, ReproScope returns an insufficient-evidence result instead of an overall score.

## Scope and Limitations

- ReproScope analyzes existing materials; it does not execute paper code or perform the reproduction itself.
- If one result file contains multiple dataset, split, scenario, or method groups, ReproScope blocks whole-column aggregation. Use `group_filters` to select one group locally.
- Known proportion metrics can be converted deterministically between percentage and fraction scales. Linear and dB values are never converted automatically.
- Local code checks epochs, optimizer, learning rate, batch size, weight decay, scheduler, and explicit seed values. Conflicting values remain ambiguous instead of being resolved arbitrarily.
- Setting extraction uses a bounded registry and deterministic rules, not a general configuration parser. Complex nesting, custom fields, and ambiguous prose still require human review.
- Metric mapping involves semantic judgment. Complex unit conversions, grouped statistics, and domain-specific metrics still require human review.
- Scores describe how strongly the available materials support reproduction reliability. They do not determine misconduct, novelty, or publication merit.
- When a remote Hy3 API is used, excerpts from the paper and experiment materials are sent to that service. Do not submit content that violates applicable data-handling requirements.
- The server only reads files under `REPROSCOPE_ALLOWED_ROOTS` and never executes commands or code found in input files.
- Modified schema 1.6 or later JSON artifacts fail integrity validation. Re-run the upstream tool instead of editing generated artifacts by hand.

## Development

Install development dependencies and run the checks:

```bash
python -m pip install -e ".[dev]"
ruff check .
ruff format --check .
pytest
python scripts/run_offline_eval.py
python -m build
```

The offline suite replays checked-in Hy3 responses through all five tools. Its two cases validate the normal scoring
path and correct abstention under insufficient evidence with 45 checks, without an API key. Use
`--output evaluation-result.json` to save a machine-readable result conforming to
[`evals/offline_evaluation_suite.schema.json`](evals/offline_evaluation_suite.schema.json). Repeat `--fixture` to run a
custom set of cases.

Additional documentation:

- [Acceptance and client validation](docs/ACCEPTANCE.md)
- [Two-client validation record](docs/CLIENT_VALIDATION_CN.md)
- [Demo workflow](docs/DEMO_SCRIPT.md)
- [0.5.0 live API validation record](docs/LIVE_VALIDATION_0_5_CN.md)
- [0.4.0 historical live validation](docs/LIVE_VALIDATION_CN.md)

## License

[Apache License 2.0](LICENSE)
