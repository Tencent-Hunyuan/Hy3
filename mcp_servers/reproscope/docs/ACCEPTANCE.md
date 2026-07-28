# MCP Client Acceptance

Do not mark a client as passed until the exact packaged server, endpoint configuration, and demo inputs have been
tested. Never capture an API key in screenshots or recordings.

## Current Matrix

| Client or path | Tool discovery | Live Hy3 call | Artifact written | Status |
| --- | --- | --- | --- | --- |
| Local current-code E2E | Covered by stdio tests | 0.5.0 TokenHub five-tool run passed | Primary artifacts, hashes, lineage, and five run manifests verified | Passed locally |
| CodeBuddy | User reports the current workflow matches the project description | User-reported | User-reported | Client evidence not independently rechecked in the current audit |
| Visual Studio Code 1.129.1 | Five tools captured | Real `reproscope_compare_results` call captured | `compare_e91ecd751b02` and completed run manifest verified | Passed with stored evidence |
| Cursor or Cline | Not required | Not run | Not run | Optional additional client |

Automated tests additionally initialize the server through both an in-memory MCP session and a real stdio subprocess.
They are protocol regression tests, not substitutes for the second GUI client requirement.

Synthetic workflow tests also run the persisted claim, comparison, score, graph, report, and run-manifest chain. They cover
insufficient-evidence abstention, deterministic extraction of a training-budget mismatch, rejection of a score combined
with a different comparison run, and undefined relative change when the paper value is zero. Hy3 responses are
deterministic fixtures in these tests; they validate server orchestration and safeguards, not model quality.

`python scripts/run_offline_eval.py` is the repeatable acceptance baseline for the complete five-tool chain. It runs a
normal scoring case and an insufficient-evidence case, checks 45 claim, statistic, setting, score, abstention, graph,
report, and lifecycle invariants, and exits nonzero on failure. The suite reports Correct Abstention Rate and its JSON
output follows `evals/offline_evaluation_suite.schema.json`. This is an orchestration evaluation and does not replace
live Hy3 or GUI-client validation.

Group-filter regressions cover CSV, JSON, and JSONL. `examples/sample_mixed_results.csv` can be used for a manual check:
without filters, aggregation is blocked; with `{"dataset":"Dataset-A","split":"test","method":"proposed"}`, the selected
accuracy mean is `0.88` with `sample_count=2`. Pass the same filters to scoring.

The current sanitized TokenHub record is in [LIVE_VALIDATION_0_5_CN.md](LIVE_VALIDATION_0_5_CN.md); the
[0.4.0 record](LIVE_VALIDATION_CN.md) remains an immutable historical snapshot. These records distinguish direct API
validation from user-reported CodeBuddy validation and do not treat a GUI-client configuration file as proof of a
client run.

The two-client evidence record is in [CLIENT_VALIDATION_CN.md](CLIENT_VALIDATION_CN.md). Visual Studio Code evidence
includes five-tool discovery, a real comparison call, deterministic output fields, and a completed local run manifest.

## Shared Preparation

1. Install the project into `.venv` with `python -m pip install -e ".[dev]"`.
2. Configure TokenHub using `.mcp.json`; keep the API key in private client settings only.
3. On Windows, replace `command` with the absolute `.venv/Scripts/python.exe` path.
4. Set `REPROSCOPE_ALLOWED_ROOTS` to the absolute `mcp_servers/reproscope` directory.
5. Restart the client and verify all five tools are listed.

## CodeBuddy Check

1. Select **Try to Run** in the MCP settings.
2. Run `reproscope_extract_claims` on `examples/sample_paper.md`.
3. Confirm the output includes the reported `0.91` accuracy, `0.86` baseline, `0.88` ablation, and missing package
   versions/per-seed statistics.
4. Confirm citations contain both `paper_1` and a non-empty locator such as `L1-L9`.
5. Confirm `extract_claims.json` exists below `REPROSCOPE_WORKSPACE`.
6. Run `reproscope_compare_results` with `examples/sample_results.csv` and the claim artifact from step 5; confirm
   the locally calculated values below and that returned claim IDs exist in the claim artifact.
7. Run `reproscope_score_paper` with the claim and comparison artifacts.
8. Run `reproscope_build_evidence_graph` with all three analysis artifacts and confirm `graph_validated=true`.
9. Run `reproscope_render_report` with the graph artifact and confirm the Markdown report contains a graph summary,
   an upstream artifact inventory, and direct-parent lineage.
10. Confirm `report_manifest.json` exists, lists the Markdown artifact with its file hash, and does not list itself.
11. Confirm each Tool run directory contains `run_manifest.json` with a completed status and ordered status history.

## Visual Studio Code Check

The 2026-07-28 validation used VS Code 1.129.1 with workspace `.vscode/mcp.json` configuration.

1. Confirm `hy3Reproscope` is running in `MCP: List Servers`.
2. Confirm all five ReproScope tools are enabled in Configure Tools.
3. Run `reproscope_compare_results` with the synthetic paper, CSV, and log inputs.
4. Confirm `accuracy` has `sample_count=5`, `reproduced_value=0.876`, and `absolute_delta=-0.034`.
5. Confirm `compare_e91ecd751b02/run_manifest.json` is completed.
6. Preserve credential-free screenshots under `docs/assets/`.

## Cursor Check

Use Cursor only as an optional additional client:

1. Create `.cursor/mcp.json` in the opened project and paste the `mcpServers` object from `.mcp.json`.
2. Replace `command`, `HY3_API_KEY`, and `REPROSCOPE_ALLOWED_ROOTS` with private absolute values.
3. Restart Cursor and open MCP settings; confirm `hy3-reproscope` is connected and lists five tools.
4. Run `reproscope_compare_results` with `examples/sample_paper.md` and `examples/sample_results.csv`.
5. Confirm `accuracy` has `sample_count=5`, `reproduced_value=0.876`, and a locally computed delta of `-0.034`.
6. Save a screenshot showing the tool name, success state, and computed fields, with credentials excluded.

## Cline Check

Use Cline as the alternative if Cursor is unavailable:

1. Install Cline in VS Code and open MCP Servers settings.
2. Add the same stdio object and restart the MCP server.
3. Confirm five tools are visible.
4. Run the same comparison call and verify the deterministic values listed above.
5. Save a credential-free screenshot for the PR description.

## Final Evidence

The Visual Studio Code client/version, operating system, Python version, server version, tools, call, and artifact path
are recorded. Before marking the PR ready, preserve fresh CodeBuddy evidence and add the final demo GIF under
`docs/assets/`.
