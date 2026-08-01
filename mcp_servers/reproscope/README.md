# Hy3 ReproScope MCP Server

Hy3 ReproScope is an MCP server for research evidence auditing with paper reproduction review, technology-transfer assessment, and static repository reproducibility auditing. It uses Hy3 to understand papers, experiment artifacts, patent descriptions, design documents, and open-source solutions, while local code owns statistical recalculation, fixed-rubric aggregation, source validation, repository parsing, and report generation.

Version 0.15.0 also includes an experimental, advisory ISAC physical-layer profile. The generic audit remains the
default, and ISAC findings never change the generic reliability score.

The server runs locally over stdio and works with MCP clients such as CodeBuddy, WorkBuddy, Cursor, and Cline.

This project is an entry for the Tencent Hunyuan track of the Tencent Rhino-Bird 2026 practical issue "Build an MCP Server powered by Hy3."

English | [简体中文](README_CN.md)

## Features

- **Extract empirical claims**: identify metrics, datasets, experimental settings, baselines, ablations, and missing details.
- **Compare reproduction results**: map paper metrics to CSV, JSON, or JSONL columns, recalculate statistics, and check common experiment settings locally.
- **Assess reproduction reliability**: evaluate six dimensions covering result agreement, setup transparency, baselines, ablations, statistical reporting, and implementation availability.
- **Inspect ISAC evidence when requested**: classify communication-and-sensing assumptions, metrics, evidence level,
  and profile risks using a versioned local registry and citation-gated Hy3 output.
- **Extract technical solution profiles**: organize objectives, components, dependencies, assumptions, resource requirements, and implementation, license, or provenance signals.
- **Assess transfer feasibility**: compare a source solution with a target project context to identify compatible assumptions, reusable components, adaptations, risks, and validation steps.
- **Audit repository reproducibility conditions**: statically extract Python constraints, dependencies, lockfiles, entrypoints, installation and test commands, and environment-variable names.
- **Preserve review evidence**: retain source files, page or line locators, content hashes, and artifact lineage.
- **Generate structured reports**: produce source-linked JSON, evidence graphs, and Markdown reports with artifact lineage.

## How It Works

```mermaid
flowchart TB
    subgraph R["Paper reproduction review"]
        A["Paper and supplements"] --> B["Extract claims"]
        C["Results and logs"] --> D["Compare results"]
        B --> D --> E["Reliability score"] --> F["Evidence graph and report"]
    end
    subgraph T["Technology-transfer assessment"]
        G["Paper, patent, or open-source solution"] --> H["Extract solution profile"]
        I["Target project context"] --> J["Assess transfer feasibility"]
        H --> J --> K["Transfer evidence graph"] --> L["Transfer decision report"]
    end
    subgraph S["Static repository reproducibility audit"]
        M["Python repository"] --> N["Metadata, dependencies, entrypoints, and tests"] --> O["Gaps and audit artifact"]
    end
```

Hy3 handles semantic extraction, evidence association, and difference interpretation. Local Python code handles file parsing, statistical calculations, setting checks, citation validation, fixed-weight aggregation, artifact lineage, and report generation. Model output cannot override deterministic local results.

## MCP Tools

| Tool | Key inputs | Output |
| --- | --- | --- |
| `reproscope_extract_claims` | Paper paths, analysis focus, and optional `generic`/`isac_phy`/`auto` profile | Empirical claims, settings, missing details, and optional advisory ISAC analysis |
| `reproscope_compare_results` | Paper paths, reproduction results, metric hints, optional filters/group dimensions, and a claim artifact | Metric mappings, global or per-group recalculations, differences, and claim relations |
| `reproscope_score_paper` | Paper and reproduction materials, with optional group filters, prior artifacts, and repository audit | Six-dimension assessment and evidence coverage |
| `reproscope_build_evidence_graph` | Claim, comparison, and score artifacts | Validated evidence graph |
| `reproscope_render_report` | Prior artifacts and report title | Markdown report and JSON manifest |
| `reproscope_extract_solution_profile` | Source-solution files and analysis focus | Objectives, components, dependencies, assumptions, resources, and evidence gaps |
| `reproscope_assess_transfer` | Source solution, target context, profile artifact, and optional repository audit | Six-dimension assessment, reuse decisions, adaptations, risks, and validation plan |
| `reproscope_build_transfer_graph` | Profile and transfer-assessment artifacts | Validated transfer evidence graph |
| `reproscope_render_transfer_report` | Profile, assessment, and optional transfer-graph artifacts | Markdown decision report and JSON manifest |
| `reproscope_audit_repository` | Python repository directory and optional file limit | Reproduction conditions, source inventory, readiness metrics, and gaps |

The paper workflow uses the first five tools, the transfer workflow uses the next four, and repository auditing uses
the tenth tool. The first three paper tools and first two transfer tools use Hy3. Both report tools, both evidence
graphs, and repository auditing run entirely in local code.

### Read-only MCP Resources

The server also exposes read-only resources for client-side inspection:

| Resource | Purpose |
| --- | --- |
| `reproscope://metadata` | Package version, Artifact Schema, and execution-safety policy |
| `reproscope://isac/registry` | ISAC registry versions, hashes, and collection counts |
| `reproscope://run/{run_id}/summary` | Validated recovery guidance for a persisted run |
| `reproscope://run/{run_id}/manifest` | The validated lifecycle manifest for one run |

Reading a resource never invokes Hy3, resumes a run, or executes repository code. Recovery summaries distinguish
completed artifacts that can be reused from failed or running records that require manual inspection or a fresh
caller-controlled restart.

## Quick Start

Prerequisites:

- Python 3.11 or later
- A working Hy3 API key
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

The current version must be installed from source.

For the verified 0.15.0 development and CI environment, install the checked-in exact-version lockfile before
installing the local project without resolving a second dependency graph:

```bash
python -m pip install --require-hashes -r requirements.lock
python -m pip install -e . --no-deps
```

The lockfile pins package versions and includes SHA-256 hashes for universal, source, and platform-specific
distributions. Install it with `--require-hashes` so a changed or unlisted download fails closed. Repository audits
expose the same coverage through `download_hash_count`, `download_hash_coverage`, and `download_hashes_complete`.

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

### 3. Run the Example

The `examples/` directory contains synthetic, non-production input sets for the paper, transfer, repository, and ISAC
paths.

Paper reproduction review:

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

Experimental ISAC profile:

- `sample_isac_paper.md`: synthetic integrated sensing and communication material
- `sample_radar_note.md`: radar-only negative/insufficient-evidence material

```text
Use reproscope_extract_claims on examples/sample_isac_paper.md with
domain_profile="auto". Show the profile activation, evidence level, canonical
metrics, assumptions, advisory findings, registry versions, and warnings.
```

Use `domain_profile="generic"` to keep the default audit, `"isac_phy"` to opt in explicitly, or `"auto"` to enable
ISAC only after conservative local detection. Explicit activation does not manufacture evidence: unsupported fields
are removed or downgraded to `unknown`.

Technology-transfer assessment:

- `sample_solution.md`: source solution that requires a CUDA GPU
- `sample_target_context.md`: target constraints for a CPU-only industrial gateway

```text
Use hy3-reproscope to profile examples/sample_solution.md and assess its
feasibility in examples/sample_target_context.md.
Identify directly reusable and adaptable components, key risks, a validation
plan, and generate the transfer assessment report.
```

Static repository reproducibility audit:

```text
Use reproscope_audit_repository to audit mcp_servers/reproscope.
List the Python constraint, dependencies and lockfiles, startup entrypoints,
installation and test commands, environment-variable names, and missing
reproduction conditions. Do not execute repository code or commands.
```

Pass the generated `repository_audit.json` to `reproscope_score_paper` or `reproscope_assess_transfer` through
`repository_audit_artifact_path`. The server verifies artifact integrity and exact parent lineage, then adds static
gaps to implementation availability, evidence reliability, dependency feasibility, or validation readiness without
automatically changing scores. Repository-to-paper or repository-to-solution association is caller supplied, and a
static audit does not show that dependencies, entrypoints, or test commands ran successfully.

## Inputs and Outputs

### Supported Files

| File types | Use |
| --- | --- |
| PDF, Markdown, TXT | Papers, supplements, and experiment descriptions |
| CSV, JSON, JSONL | Structured experiment results |
| YAML, YML, LOG | Configurations and training logs; bounded nested YAML/key-value log summaries |

`reproscope_audit_repository` uses a separate bounded scanner that also supports root `pyproject.toml`, `setup.cfg`,
requirements files, Conda environment files, common lockfiles, README shell blocks, and a limited number of `.py`
files. It uses `tomllib`, `configparser`, and `ast` for static parsing and never executes discovered commands,
entrypoints, or Python files.

The audit result records `execution_policy=static_read_only` and a default-deny, non-executing third-party execution
preflight. A requested command is represented only by a SHA-256 digest and is refused until an independently reviewed
external sandbox can enforce resource, network, credential, and output limits. ReproScope does not run subprocesses or
install repository dependencies.

The separate `hy3_reproscope_mcp.execution.run_controlled_command` API can run one allowlisted Python script only
through `bubblewrap` (Linux) or `sandbox-exec` (macOS), with no shell, no inherited credentials, an in-root working
directory, bounded resources/output, and disabled network. It refuses to run when the external sandbox is unavailable;
the MCP repository-audit tool never calls this API.

The repository-audit tool accepts an optional `execution_command` solely to make that refusal auditable in the returned
artifact. It never starts the command, even when the requested path is inside the allowed root.

YAML inputs use a safe, alias-free PyYAML loader; custom Python tags, aliases, excessive nesting, and oversized
structures are rejected or bounded. Logs remain available as line-addressable evidence while common `key=value`/
`key: value` fields are exposed in a bounded structured summary. A deliberately minimal environment that omits the
runtime YAML dependency retains plain YAML as UTF-8 text and records parser status instead of guessing.

Source text is always untrusted evidence. The default `REPROSCOPE_PROMPT_INJECTION_POLICY=reject` boundary refuses
sources that match the detector before any Hy3 request. `warn` is an explicit compatibility escape hatch for manually
reviewed data only; it never makes source text actionable. Unicode controls, literal patterns, and common Base64,
percent-encoded, and Unicode-escaped instruction forms are checked, but an empty detector result is never a security
clearance.

### Experiment Groups

When a CSV, JSON, or JSONL file contains multiple experiment groups, use the same `group_filters` in comparison and scoring to select one group:

```json
{
  "dataset": "Dataset-A",
  "split": "test",
  "method": "ours"
}
```

To inspect multiple groups in one comparison, pass `group_by` only to `reproscope_compare_results`:

```json
{
  "group_by": ["dataset", "method"]
}
```

After Hy3 maps metrics to source columns, Python recalculates sample count, mean, sample standard deviation, and
paper-relative deltas for each real joint group. Results are stored in `group_metric_comparisons` and included in the
Markdown report and evidence graph. Mixed-source global aggregation remains blocked. Value matching is
case-insensitive, common aliases such as `dataset_name`, `data_split`, and `model_name` are supported, and one request
may inspect at most 100 candidate combinations; apply `group_filters` first when the limit would be exceeded.

When at least two groups are available for the same metric, source, and result column, the server also produces
`group_stability_summaries`. Python deterministically calculates the mean and sample standard deviation of group
means, the observed range and endpoint groups, and the largest absolute paper delta. These summaries expose variation
across datasets, scenarios, or methods without labeling the endpoints as best or worst or changing reliability scores.
Range-to-reported percentages are omitted for dB metrics.

Each global or group-scoped metric that contributes to statistics also carries `data_quality`: filtered row count,
valid numeric values, missing values, non-numeric values, non-finite values, and the valid ratio. The counts must
partition the total, excluded values produce a warning, and the same diagnostics appear in reports and evidence
graphs. These fields disclose input completeness without automatically reducing reliability scores.

### Output Artifacts

Artifacts are stored under `.hy3-reproscope/` by default:

| Artifact | Contents |
| --- | --- |
| `extract_claims.json` | Empirical claims, settings, missing details, profile activation, and optional ISAC analysis |
| `compare_results.json` | Metric mappings, data quality, global/per-group recalculations, stability, three-way Claim relations, and coverage diagnostics |
| `reliability_score.json` | Six-dimension assessment and evidence coverage |
| `evidence_graph.json` | Claim, source, reproduction-result, assessment relations, and layered coverage metrics |
| `reproscope_report.md` | Final review report |
| `report_manifest.json` | Report inputs, direct parents, and the Markdown file hash |
| `solution_profile.json` | Objectives, components, dependencies, assumptions, resources, and evidence signals |
| `transfer_assessment.json` | Conditional transfer score, reuse decisions, adaptations, risks, and validation plan |
| `transfer_graph.json` | Source conditions, target context, invalidations, component transfer, risks, and validation relations |
| `transfer_report.md` | Technology-transfer decision report |
| `transfer_report_manifest.json` | Transfer-report inputs, direct parents, and the Markdown file hash |
| `repository_audit.json` | Repository metadata, dependencies, entrypoints, environment-variable names, readiness metrics, and gaps |
| `run_manifest.json` | Status history, sources, parents, outputs, and redacted errors for each tool call |

Each tool call creates a separate run directory. Successful calls return their primary artifacts plus
`run_manifest.json`; failed calls also preserve a failed manifest when the workspace remains writable. Unexpected
internal exception details are not copied into that manifest.

Prompt-injection detection is a best-effort signal, never an authorization decision or an absolute protection claim.
Source excerpts remain quoted untrusted data; empty detection is not clearance, and deterministic local results remain
authoritative over model prose.

Current schema 1.21 JSON artifacts contain a canonical payload hash. Comparison, score, both graph types, and transfer artifacts also record each direct parent's role, run ID, path, and file hash; downstream tools verify those references before combining artifacts. Final reports list the upstream artifacts actually read and their hashes, while report manifests record the audit inventory and Markdown file hash. Profile-enabled artifacts and run manifests also record profile versions and package-owned registry hashes. Report and run manifests do not reference themselves, avoiding circular hashes. This detects accidental modification and same-source cross-run mixing, but it is not a digital signature or an identity guarantee.

### Claim Relationship Diagnostics

Local code calculates `claim_relation_diagnostics` after removing unknown Claim IDs and cross-category conflicts. The
diagnostics record total Claims, full support, partial support, contradictions, unassessed Claims, their IDs, and
relation coverage. Coverage is `0` when Claims exist but none receive a valid relation; it is `null` when no claim
artifact or no Claims provide a denominator.

These diagnostics expose Claims that Hy3 did not adjudicate. They do not measure whether a relation is correct and do
not automatically modify reliability scores.

### Evidence Graph Coverage Semantics

- `claim_evidence_coverage`: Claims with either a direct source or a validated three-way relation.
- `claim_source_coverage`: Claims carrying their own validated source references.
- `reproduction_assessment_coverage`: Claims related by an assessment that directly depends on locally recalculated reproduction results.
- `reproduction_support_ratio`: The fully supported share among Claims receiving a three-way judgment.
- `reproduction_partial_support_ratio`: The partially supported share among Claims receiving a three-way judgment.

Reproduction-assessment coverage only shows that supplied result material entered the Claim comparison chain. It does
not prove that the material came from an independent team or that the resulting judgment is correct.
`partially_supports` applies when only the direction, applicable conditions, or numerical magnitude is reproduced.
A Claim cannot simultaneously be supported, partially supported, and contradicted. If Hy3 returns a Claim in multiple
categories, local code removes all conflicting relations for that Claim and records a warning.

### Experimental ISAC Profile

The ISAC profile is an optional layer on `reproscope_extract_claims`; it is not a separate server or score. It bundles
a versioned taxonomy, 24 canonical metrics, 28 assumptions, and 12 risk rules. The server records registry hashes,
removes model-proposed identifiers outside those registries, and requires validated current-paper citations for
classifications and observations. A `pass` or `risk` finding without a valid citation is downgraded to `unknown`.

The profile distinguishes analytical, simulation, hardware-in-the-loop, SDR, over-the-air, and real-world dataset
evidence, but this classification remains model-assisted and reviewable. All domain findings set
`affects_score=false`; the profile does not predict target performance, establish deployment readiness, or provide a
held-out calibration claim.

An offline calibration helper is available for explicitly labelled Evidence Cards (`scripts/run_isac_calibration.py`).
It reports descriptive activation metrics, aggregate and per-rule risk metrics, exact citation-set accuracy, UAR/CAR,
and inter-run stability. Threshold selection is calibration-only and is applied to held-out cases only after freezing.
The checked-in fixture is synthetic; no expert-labelled or held-out ISAC benchmark is claimed. Human labels must be
supplied through `load_expert_calibration_cases`; the CLI's `--require-human-annotations` additionally requires a
two-annotator adjudication record, frozen splits, de-identified source policy, and per-case content hashes. Candidate
publication metadata is deliberately rejected as ground truth.
Strict imports also require de-identified annotator IDs, an adjudication record ID, a frozen source manifest whose
SHA-256 values match every case, and an observed inter-annotator agreement value. Reports include separate label and
prediction fingerprints so a held-out result can be reproduced without publishing the labelled source material.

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

## Transfer Feasibility Rubric

| Dimension | Weight |
| --- | ---: |
| Source evidence reliability | 20% |
| Assumption compatibility | 20% |
| Dependency feasibility | 15% |
| Resource feasibility | 15% |
| Adaptation manageability | 15% |
| Validation readiness | 15% |

The transfer rubric also requires at least 50% assessed weight. A high-risk item or rubric coverage below 80% prevents a `promising` verdict even when the normalized score is high.

## Scope and Limitations

- ReproScope analyzes existing materials; it does not execute paper code or perform the reproduction itself.
- If one result file contains multiple dataset, split, scenario, or method groups, ReproScope blocks whole-column aggregation. Use `group_filters` for one group or bounded `group_by` analysis for up to 100 candidate combinations.
- Cross-group stability summaries only describe variation in the supplied groups. They do not control group composition, sample-size comparability, or experimental conditions and cannot independently establish robustness or generalization.
- Metric data-quality diagnostics only count value types and valid coverage in structured result columns. Missingness mechanisms, outlier causes, and whether exclusions are justified still require review against the experiment design.
- Evidence-graph reproduction-assessment coverage does not verify reproducer identity, experimental independence, or data authenticity and is not an independent-reproduction rate.
- Known proportion metrics can be converted deterministically between percentage and fraction scales. Common metric-specific linear units (latency time, throughput, and spectral efficiency) are converted only when both units are explicit and compatible. A missing or unsupported unit on either side yields `unresolved_metric_unit` and requires manual review; dB values are never converted automatically.
- Local code checks epochs, optimizer, learning rate, batch size, weight decay, scheduler, and explicit seed values. Conflicting values remain ambiguous instead of being resolved arbitrarily.
- Setting extraction uses a bounded registry and deterministic rules, not a general configuration parser. Complex nesting, custom fields, and ambiguous prose still require human review.
- Metric mapping involves semantic judgment. Unknown or domain-specific units, grouped statistics, and custom metrics still require human review.
- The experimental ISAC profile uses a bounded registry and synthetic regression fixtures. Its taxonomy and risk
  findings are advisory and are not a substitute for domain-expert review or real-system validation.
- Scores describe how strongly the available materials support reproduction reliability. They do not determine misconduct, novelty, or publication merit.
- Transfer assessments are conditional on the supplied target context and never provide point performance predictions without target measurements.
- License, patent, and provenance findings are screening signals, not conclusions about validity, infringement, or other legal questions.
- When a remote Hy3 API is used, excerpts from the paper and experiment materials are sent to that service. Do not submit content that violates applicable data-handling requirements.
- The server only reads files under `REPROSCOPE_ALLOWED_ROOTS` and never executes commands or code found in input files.
- Repository auditing ignores `.env` contents and only extracts variable names from `.env.example` and static Python syntax. It does not prove that declared dependencies can be installed.
- Repository auditing is bounded by Python-file count, per-file size, and total scanned bytes. Truncated scans return a warning and an explicit incomplete-scan gap.
- Modified schema 1.6 or later JSON artifacts fail integrity validation. Re-run the upstream tool instead of editing generated artifacts by hand.

## Development

Install the exact development/CI dependency set and run the checks:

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

The repository-root `.github/workflows/reproscope-ci.yml` runs the same locked install, lint, tests, offline
evaluations, package build, distribution content check, and `pip check` across Linux, Windows, and macOS, with
additional Python 3.12 and 3.13 jobs on Linux. `mcp_servers/reproscope/.github/workflows/ci.yml` mirrors the portable
package-level gate for extracted-repository use. Live Hy3 calls are never part of push/PR CI. They are available only
through a manually approved `workflow_dispatch` input and protected `live-validation` environment secrets. The three
live scripts force `REPROSCOPE_PROMPT_INJECTION_POLICY=reject` and validate their redacted JSON summary before printing;
the gate rejects leaked credential fields, invalid hashes, non-completed manifests, or any execution flag other than
`false`.

`scripts/run_live_wheel_validation.py` is a separate wheel smoke runner. Its `--execute` path is default-deny and
requires both `REPROSCOPE_RUN_LIVE=1` and the explicit `REPROSCOPE_ALLOW_CONTROLLED_EXECUTION=1` opt-in; it is not a
sandbox and must never be pointed at an unreviewed third-party repository. Without `--execute`, it only verifies the
wheel metadata and SHA-256 digest.

The paper-workflow offline suite replays checked-in Hy3 responses through all five tools. Its two cases validate the normal scoring
path and correct abstention under insufficient evidence with 49 checks, without an API key. Use
`--output evaluation-result.json` to save a machine-readable result conforming to
[`evals/offline_evaluation_suite.schema.json`](evals/offline_evaluation_suite.schema.json). Repeat `--fixture` to run a
custom set of cases.

The transfer suite replays the four-tool workflow across normal and insufficient-target-context cases. It performs
67 checks, measures correct abstention separately, uses the same machine-readable result schema, and supports
`--fixture`, `--workspace`, and `--output`.

Additional documentation:

- [Acceptance and client validation](docs/ACCEPTANCE.md)
- [Two-client validation record](docs/CLIENT_VALIDATION_CN.md)
- [Demo workflow](docs/DEMO_SCRIPT.md)
- [0.15.0 live validation record](docs/LIVE_VALIDATION_0_15_CN.md)
- [0.15.0 sanitized live-validation index](docs/LIVE_VALIDATION_0_15_INDEX.json)
- [Takeover and completion plan](docs/TAKEOVER_AND_COMPLETION_PLAN_CN.md)
- [0.5.0 live API validation record](docs/LIVE_VALIDATION_0_5_CN.md)
- [0.4.0 historical live validation](docs/LIVE_VALIDATION_CN.md)

## License

[Apache License 2.0](LICENSE)
