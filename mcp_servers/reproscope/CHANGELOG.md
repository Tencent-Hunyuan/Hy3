# Changelog

## Unreleased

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
