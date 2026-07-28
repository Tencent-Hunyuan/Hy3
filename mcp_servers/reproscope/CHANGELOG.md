# Changelog

## 0.5.0 - 2026-07-26

- Detect mixed dataset, split, scenario, and method groups in tabular reproduction results.
- Block unsafe whole-column metric aggregation with an explicit ambiguous-group status and actionable warnings.
- Add a deterministic metric alias registry and explicit fraction, percentage, linear, and decibel scales.
- Convert percentage and fraction values when safe, while rejecting alias conflicts and unsafe linear/dB conversion.
- Allow comparisons to consume a validated claim artifact and sanitize supported/contradicted claim IDs locally.
- Embed canonical payload hashes in JSON artifacts and reject modified schema 1.6 artifacts.
- Record exact parent artifact roles, run IDs, paths, and hashes across comparison, score, graph, and report workflows.
- Use byte-stable UTF-8 artifact writes so file hashes remain identical across Windows, Linux, and macOS.
- Add local dataset, split, scenario, and method filters for CSV, JSON, and JSONL experiment groups.
- Require comparison and scoring artifacts to use the same normalized group-filter contract.
- Extract and normalize common experiment settings locally from paper text, logs, YAML-like text, and structured data.
- Reconcile epochs, optimizer, learning rate, batch size, weight decay, scheduler, and explicit seed values before
  accepting model-proposed setting differences.
- Add a report artifact inventory with exact paths, file hashes, payload hashes, schemas, and direct-parent lineage.
- Write `report_manifest.json` with the Markdown report hash while deliberately excluding a self-reference.
- Persist `run_manifest.json` for every tool with created, running, completed, or failed status history and redacted
  unexpected errors.
- Add a no-key, two-case offline evaluation suite that replays the complete five-tool workflow, checks 45 deterministic
  invariants, measures correct abstention under insufficient evidence, emits schema-defined JSON, and runs in CI.
- Validate the 0.5.0 five-tool workflow against TokenHub, including two real structured-output repair requests and
  completed lifecycle manifests for every tool.
- Make the live validator recover a sanitized summary from completed artifacts and reject source/distribution version
  mismatches before issuing API requests.
- Validate Visual Studio Code 1.129.1 as the second MCP client with five-tool discovery, a real comparison call,
  deterministic result checks, stored screenshots, and a completed local run manifest.
- Prevent decimal tails such as the `0003` in `learning_rate=0.0003 epochs=100` from being extracted as epoch values.
- Bump the structured artifact schema to 1.10 for grouping, metric-scale, claim-run, integrity, parent-lineage,
  group-filter, deterministic-setting, report-manifest, and run-lifecycle metadata.
- Add full synthetic workflows for insufficient-evidence abstention, setting-difference reporting, cross-run artifact
  rejection, and zero-denominator uncertainty.
- Ignore non-finite values in deterministic CSV/JSON/JSONL statistics and reject non-finite model fields.
- Mark relative delta and difference severity as unknown when the reported paper value is zero.
- Add repeatable stdio entrypoint smoke checks and an explicit opt-in real Hy3 workflow validator.
- Document the 0.4.0 TokenHub validation, current client evidence, and public Rhino-Bird MCP PR research.

## 0.4.0 - 2026-07-19

- Add a deterministic Claim-Evidence-Result Graph built from validated claim, comparison, and score artifacts.
- Distinguish observed, deterministically derived, inferred, speculative, and unknown graph evidence.
- Validate graph endpoints, source closure, metrics, source hashes, and upstream run lineage.
- Add graph coverage, contradiction, orphan-claim, setting-coverage, and reproduction-support metrics.
- Optionally include a validated evidence-graph summary in deterministic Markdown reports.
- Add Python 3.11-3.13 CI with tests, builds, and isolated wheel installation.

## 0.3.0 - 2026-07-16

- Preserve complete source inventories and attach validated full references to model citations.
- Reject stale or unrelated prior-analysis and report artifacts through SHA-256 lineage checks.
- Distinguish insufficient evidence from a zero score and report fixed-rubric coverage separately.
- Calculate deterministic numeric summaries for tabular JSON and JSONL reproduction results.
- Include source hashes, rubric coverage, and unassessed dimensions in deterministic reports.

## 0.2.0 - 2026-07-15

- Add Tencent Cloud TokenHub request adaptation for `hy3` and `hy3-preview`.
- Add stable page/line evidence segments and reject unknown citation locators.
- Calculate CSV mean, sample standard deviation, sample count, and metric deltas locally.
- Replace model-selected score weights with a fixed six-dimension reliability rubric.
- Add paper-only assessment safeguards and evidence coverage reporting.
- Add `reproscope_render_report` for deterministic Markdown report generation.
- Add CodeBuddy/Cursor acceptance and demo recording procedures.

## 0.1.0 - 2026-07-14

- Initial FastMCP stdio server, safe local loaders, Hy3 client, three analysis tools, artifacts, and tests.
