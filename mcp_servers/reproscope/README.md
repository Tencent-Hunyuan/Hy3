# Hy3 ReproScope MCP Server

Hy3 ReproScope is a local MCP server for research reproduction review and technology-transfer assessment. It uses Hy3 to extract structured evidence from papers, experiment materials, patents, design documents, and open-source solutions. Local Python code then recalculates statistics, aggregates fixed rubrics, validates artifacts, builds evidence graphs, and renders reports.

The server runs over stdio and works with MCP clients such as CodeBuddy, WorkBuddy, Visual Studio Code, Cursor, and Cline. It also provides a read-only Python repository audit and an optional experimental ISAC physical-layer review.

This project is developed for the Tencent Rhino-Bird 2026 "Build an MCP Server powered by Hy3" practical issue.

English | [简体中文](README_CN.md)

## Demo

[Watch the CodeBuddy MCP demo (MP4, 24.3 MiB)](docs/assets/demo-0.15.0-codebuddy-mcp.mp4)

The recording shows real stdio MCP report calls, rejection of mismatched artifact paths or lineage, and successful
transfer-report generation with `status=completed`, Artifact Schema 1.21, and `graph_validated=true`. The
[client evidence record](docs/CLIENT_VALIDATION_CN.md) also documents ten-tool discovery in CodeBuddy and Visual
Studio Code. The repository inputs used in the demo are synthetic.

## Features

- **Paper reproduction review**: extract empirical claims, settings, metrics, baselines, and ablations; compare local results and assess evidence completeness.
- **Deterministic result comparison**: read CSV, JSON, or JSONL results and recalculate sample counts, means, standard deviations, and deltas in Python.
- **Technology-transfer assessment**: profile components, dependencies, assumptions, and resources, then derive reuse, adaptation, risk, and validation plans for a target context.
- **Static repository audit**: inspect Python constraints, dependencies, lockfiles, entrypoints, setup/test commands, and configuration declarations without running repository code.
- **Traceable artifacts**: record source locators, SHA-256 digests, parent artifacts, run states, and Artifact Schema metadata.
- **Evidence graphs and reports**: produce locally validated graphs, JSON manifests, and Markdown reports.
- **Evidence-aware abstention**: avoid an overall score or strong transfer conclusion when assessable evidence is insufficient.
- **Experimental ISAC review**: explicitly enable or conservatively auto-activate a physical-layer review whose findings never modify the generic score.

## How It Works

```mermaid
flowchart TB
    subgraph R["Paper reproduction review"]
        A["Paper and supplements"] --> B["Extract empirical claims"]
        C["Results and training logs"] --> D["Local recalculation and comparison"]
        B --> D --> E["Reliability assessment"] --> F["Evidence graph and report"]
    end
    subgraph T["Technology-transfer assessment"]
        G["Paper, patent, or open-source solution"] --> H["Extract solution profile"]
        I["Target project context"] --> J["Conditional transfer assessment"]
        H --> J --> K["Transfer graph and report"]
    end
    subgraph S["Static repository audit"]
        L["Python repository"] --> M["Dependencies, entrypoints, and declarations"] --> N["Reproduction conditions and gaps"]
    end
```

Hy3 handles claim extraction, metric semantics, evidence relationships, and transfer reasoning. Local Python code enforces path restrictions, parses files, recalculates statistics, validates citations, applies fixed rubrics, checks artifact lineage, and renders reports. Model output cannot override locally recalculated values or structural validation.

## MCP Tools

| Tool | Key inputs | Output |
| --- | --- | --- |
| `reproscope_extract_claims` | Paper paths, review focus, optional profile | Claims, settings, missing details, and optional ISAC analysis |
| `reproscope_compare_results` | Paper, reproduced results, metric hints, optional claim artifact | Metric mappings, local calculations, deltas, and Claim relations |
| `reproscope_score_paper` | Paper, reproduction materials, and prior artifacts | Six-dimension reliability assessment and evidence coverage |
| `reproscope_build_evidence_graph` | Claim, comparison, and score artifacts | Validated paper evidence graph |
| `reproscope_render_report` | Prior artifacts and report title | Markdown review report and JSON manifest |
| `reproscope_extract_solution_profile` | Solution materials and focus | Objectives, components, dependencies, assumptions, and resources |
| `reproscope_assess_transfer` | Source solution, target context, and profile | Conditional transfer assessment, risks, and validation plan |
| `reproscope_build_transfer_graph` | Solution profile and transfer assessment | Validated transfer evidence graph |
| `reproscope_render_transfer_report` | Profile, assessment, and transfer graph | Markdown transfer report and JSON manifest |
| `reproscope_audit_repository` | Python repository directory | Static reproduction conditions, readiness metrics, and gaps |

The first three paper tools and first two transfer tools call Hy3. Both evidence graphs, both reports, and repository auditing are generated deterministically in local code.

## Quick Start

Prerequisites:

- Python 3.11 or later
- A working Hy3 API key or OpenAI-compatible Hy3 endpoint
- An MCP client with stdio support

### 1. Install

After cloning the repository, install the Python package from the repository root with one pip command:

```bash
python -m pip install ./mcp_servers/reproscope
```

This satisfies the one-command package-install requirement for the Python MCP server; an npm package is not needed.
Using an isolated virtual environment is recommended:

```bash
python -m venv mcp_servers/reproscope/.venv
```

Windows:

```powershell
.\mcp_servers\reproscope\.venv\Scripts\python.exe -m pip install .\mcp_servers\reproscope
```

Linux / macOS:

```bash
./mcp_servers/reproscope/.venv/bin/python -m pip install ./mcp_servers/reproscope
```

To reproduce the verified project environment exactly, install the download-hashed lockfile first. Editable
installation is reserved for local development:

```bash
cd mcp_servers/reproscope
python -m pip install --require-hashes -r requirements.lock
python -m pip install -e . --no-deps
```

The current version is installed from source and is not published on PyPI.

### 2. Add the Server to an MCP Client

The following example uses Tencent Cloud TokenHub. Replace the Python path, allowed root, and API key:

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

Use [.mcp.json](.mcp.json) or the [client examples](examples/mcp-config/) as editable templates. The server does not automatically load `.env`; inject real credentials through the MCP client or the parent process's private environment.

### 3. Run the Examples

All files under `examples/` are public synthetic materials and do not represent real papers or projects.

Paper reproduction review:

```text
Use hy3-reproscope to analyze examples/sample_paper.md and compare it with
examples/sample_results.csv and examples/sample_train.log.
Extract the main empirical claims, assess reliability, build the evidence graph,
and generate a Markdown report.
```

The sample paper reports accuracy `0.91`; five reproduced runs have a mean of `0.876`, an absolute delta of `-0.034`, and a relative delta of `-3.7363%`. Local Python code calculates these values.

Technology-transfer assessment:

```text
Profile examples/sample_solution.md and assess its feasibility in
examples/sample_target_context.md. List reusable components, required adaptations,
key risks, and validation steps, then generate the transfer report.
```

Static repository audit:

```text
Use reproscope_audit_repository to audit mcp_servers/reproscope.
List Python constraints, dependencies and lockfiles, entrypoints, setup/test
commands, and missing reproduction conditions. Do not execute repository code.
```

Experimental ISAC review:

```text
Use reproscope_extract_claims to analyze examples/sample_isac_paper.md with
domain_profile set to "auto". Report the activation reason, metrics, assumptions,
risk findings, and citations.
```

## Inputs and Outputs

### Supported Inputs

| Input | Use |
| --- | --- |
| PDF, Markdown, TXT | Papers, supplements, solutions, and experiment descriptions |
| CSV, JSON, JSONL | Structured experiment results |
| YAML, YML, LOG | Bounded structured summaries of configurations and training logs |
| Python repository directory | Read-only metadata, dependency, entrypoint, and declaration audit |

PDF files must contain extractable text; scanned PDFs require OCR first. Structured results can use `group_filters` to select one experiment group or bounded `group_by` analysis for joint groups. Mixed groups are never aggregated directly.

### Output Artifacts

Artifacts are stored under `.hy3-reproscope/<run_id>/` by default:

| Workflow | Primary artifacts |
| --- | --- |
| Paper reproduction | `extract_claims.json`, `compare_results.json`, `reliability_score.json`, `evidence_graph.json`, `reproscope_report.md` |
| Technology transfer | `solution_profile.json`, `transfer_assessment.json`, `transfer_graph.json`, `transfer_report.md` |
| Repository audit | `repository_audit.json` |
| Every tool | `run_manifest.json`; reports also have an independent JSON manifest |

JSON artifacts include the Schema, run ID, sources, warnings, content hashes, and parent-artifact relationships. Downstream tools verify versions, paths, hashes, and direct parents before combining artifacts.

## Key Design

### Separate Semantic Reasoning from Deterministic Computation

| Stage | Hy3 | Local Python |
| --- | --- | --- |
| Material understanding | Claims, settings, missing details, solution structure | Safe loading, source locators, and hashes |
| Metric and transfer semantics | Candidate mappings, conditions, and risk explanations | Column validation, statistics, and rule constraints |
| Assessment | Evidence judgment by dimension | Fixed weights, coverage, and abstention thresholds |
| Output | Structured candidate content | Schema, citations, lineage, evidence graphs, and reports |

### Evidence First

- Every source records a stable ID, local locator, and SHA-256 digest.
- JSON artifacts carry a canonical payload hash; report manifests record upstream artifacts and Markdown file hashes.
- Missing evidence is not automatically scored as zero; an `insufficient` result is returned when too little rubric weight can be assessed.
- Transfer conclusions remain conditional on the target context and never predict precise target performance without measurements.

### Security Boundaries

- Files must remain under `REPROSCOPE_ALLOWED_ROOTS`; artifacts can only be loaded from the separate workspace.
- Source text is always untrusted evidence. Prompt-injection detection is a mitigation, not an absolute guarantee.
- Repository auditing is static and does not install dependencies or run discovered entrypoints, tests, training jobs, or commands.
- Remote Hy3 calls transmit source excerpts; users must verify data-handling compliance before submission.

## Assessment Rubrics

Paper reproduction reliability:

| Dimension | Weight |
| --- | ---: |
| Reproduction result agreement | 30% |
| Experiment setup transparency | 20% |
| Baseline fairness | 15% |
| Ablation quality | 15% |
| Statistical reporting | 10% |
| Data and implementation availability | 10% |

Technology-transfer feasibility:

| Dimension | Weight |
| --- | ---: |
| Source evidence reliability | 20% |
| Assumption compatibility | 20% |
| Dependency feasibility | 15% |
| Resource feasibility | 15% |
| Adaptation manageability | 15% |
| Validation readiness | 15% |

Both rubrics require at least 50% assessable weight. A transfer assessment with a high-risk item or less than 80% coverage cannot return a `promising` verdict.

## Experimental ISAC Profile

The ISAC profile is an optional layer on `reproscope_extract_claims`, not a separate server or score. It bundles a versioned taxonomy, 24 canonical metrics, 28 assumptions, and 12 risk rules, and requires classifications and findings to cite valid sources from the current material.

`domain_profile="generic"` keeps the default review, `"isac_phy"` enables the profile explicitly, and `"auto"` activates only when joint communication-and-sensing signals satisfy a local threshold. Strong findings without valid citations are removed or downgraded to `unknown`; every ISAC finding sets `affects_score=false`.

The profile helps researchers locate physical-layer evidence and risks. It does not replace domain-expert review, real-system testing, or an expert-labelled held-out benchmark.

## Scope and Limitations

- ReproScope analyzes existing materials; it does not execute paper code or perform the reproduction itself.
- A static repository audit does not prove that dependencies install, commands run, or results reproduce.
- Complex PDF tables and formulas, arbitrary YAML semantics, free-form logs, and specialized units may require manual review.
- Group analysis inspects at most 100 candidate joint groups; filter complex experiment designs first.
- Scores describe support from the supplied materials and do not determine misconduct, novelty, or publication merit.
- License, patent, and provenance signals in transfer reports are screening aids, not legal conclusions.
- The ISAC profile is experimental and does not claim expert-calibrated domain performance.

## Development

```bash
python -m pip install --require-hashes -r requirements.lock
python -m pip install -e . --no-deps
ruff check .
ruff format --check .
pytest
python scripts/run_offline_eval.py
python scripts/run_transfer_offline_eval.py
python -m build --no-isolation
```

Additional documentation:

- [Client acceptance](docs/ACCEPTANCE.md)
- [Client evidence and final demo](docs/CLIENT_VALIDATION_CN.md)
- [Demo workflow](docs/DEMO_SCRIPT.md)
- [ISAC calibration interface](docs/ISAC_CALIBRATION_CN.md)

## License

[Apache License 2.0](LICENSE)
