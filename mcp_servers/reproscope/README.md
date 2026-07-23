# Hy3 ReproScope MCP Server

Hy3 ReproScope is an MCP server for reviewing paper reproduction results. Give it a paper, reproduced results, and training logs; it extracts empirical claims, compares reported and reproduced results, assesses the completeness of the available evidence, and produces a source-linked Markdown report.

The server runs locally over stdio and works with MCP clients such as CodeBuddy, WorkBuddy, Cursor, and Cline.

This project is developed for the Tencent Rhino-Bird 2026 "Build an MCP Server powered by Hy3" practical issue.

English | [简体中文](README_CN.md)

## Features

- **Extract empirical claims**: identify metrics, datasets, experimental settings, baselines, ablations, and missing details.
- **Compare reproduction results**: map paper metrics to CSV, JSON, or JSONL columns and recalculate statistics and deltas.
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

Hy3 handles semantic understanding, metric mapping, and difference interpretation. Local Python code handles file parsing, statistical calculations, citation validation, fixed-weight scoring, and report generation. Model output cannot override locally recalculated statistics.

## MCP Tools

| Tool | Key inputs | Output |
| --- | --- | --- |
| `reproscope_extract_claims` | Paper paths and analysis focus | Empirical claims, settings, and missing details |
| `reproscope_compare_results` | Paper paths, reproduction paths, and metric hints | Metric mappings, recalculated results, and differences |
| `reproscope_score_paper` | Paper and reproduction materials, with optional prior artifacts | Six-dimension assessment and evidence coverage |
| `reproscope_build_evidence_graph` | Claim, comparison, and score artifacts | Validated evidence graph |
| `reproscope_render_report` | Prior artifacts and report title | Markdown review report |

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

### Output Artifacts

Artifacts are stored under `.hy3-reproscope/` by default:

| Artifact | Contents |
| --- | --- |
| `extract_claims.json` | Empirical claims, settings, and missing details |
| `compare_results.json` | Metric mappings, recalculated results, and differences |
| `reliability_score.json` | Six-dimension assessment and evidence coverage |
| `evidence_graph.json` | Relationships among claims, evidence, results, and assessments |
| `reproscope_report.md` | Final review report |

Each tool call creates a separate run directory and returns the corresponding artifact path.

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
- Metric mapping involves semantic judgment. Complex unit conversions, grouped statistics, and domain-specific metrics still require human review.
- Scores describe how strongly the available materials support reproduction reliability. They do not determine misconduct, novelty, or publication merit.
- When a remote Hy3 API is used, excerpts from the paper and experiment materials are sent to that service. Do not submit content that violates applicable data-handling requirements.
- The server only reads files under `REPROSCOPE_ALLOWED_ROOTS` and never executes commands or code found in input files.

## Development

Install development dependencies and run the checks:

```bash
python -m pip install -e ".[dev]"
ruff check .
ruff format --check .
pytest
python -m build
```

Additional documentation:

- [Acceptance and client validation](docs/ACCEPTANCE.md)
- [Demo workflow](docs/DEMO_SCRIPT.md)
- [Live API validation record](docs/LIVE_VALIDATION_CN.md)

## License

[Apache License 2.0](LICENSE)
