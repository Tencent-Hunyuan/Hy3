# MCP Client Acceptance

Do not mark a client as passed until the exact packaged server, endpoint configuration, and demo inputs have been
tested. Never capture an API key in screenshots or recordings.

## Current Matrix

| Client or path | Tool discovery | Live Hy3 call | Artifact written | Status |
| --- | --- | --- | --- | --- |
| Local current-code E2E | Covered by stdio tests | All three Hy3-backed tools passed on TokenHub | All five workflow artifacts passed | Independently verified on 0.4.0 |
| CodeBuddy | User reports the current workflow matches the project description | User-reported | User-reported | Client evidence not independently rechecked in the current audit |
| Cursor or Cline | Pending | Pending | Pending | Required before PR is marked ready |

Automated tests additionally initialize the server through both an in-memory MCP session and a real stdio subprocess.
They are protocol regression tests, not substitutes for the second GUI client requirement.

The sanitized local TokenHub record is in [LIVE_VALIDATION_CN.md](LIVE_VALIDATION_CN.md). It distinguishes the
current-code API run from user-reported CodeBuddy validation and does not claim that a GUI-client configuration file is
itself proof of a client run.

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
6. Run `reproscope_compare_results` with `examples/sample_results.csv` and confirm the locally calculated values below.
7. Run `reproscope_score_paper` with the claim and comparison artifacts.
8. Run `reproscope_build_evidence_graph` with all three analysis artifacts and confirm `graph_validated=true`.
9. Run `reproscope_render_report` with the graph artifact and confirm the Markdown report contains a graph summary.

## Cursor Check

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

Before marking the PR ready, record client/version, operating system, Python version, server version, model, endpoint
region, tools discovered, calls tested, and artifact paths. Add the two screenshots and the demo GIF under
`docs/assets/` and update the matrix above.
