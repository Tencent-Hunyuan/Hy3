# Demo Recording Script

Target length: 60 to 120 seconds. Record the final 0.15.0 wheel, use only synthetic files under `examples/`, and hide
all credentials and private paths.

1. Show the MCP settings page with `hy3-reproscope` connected, version 0.15.0 identified, and ten tools discovered.
2. Call `reproscope_extract_claims` for `examples/sample_paper.md`; briefly show claims and evidence locators.
3. Call `reproscope_compare_results` with `examples/sample_results.csv` and the claim artifact from step 2; show
   validated claim relations, mean `0.876`, sample count `5`, absolute delta `-0.034`, and relative delta
   approximately `-3.7363%`.
4. Call `reproscope_score_paper` with the first two artifact paths; show all six fixed dimensions, their
   30/20/15/15/10/10 weights, and final band.
5. Call `reproscope_build_evidence_graph` with the three returned artifact paths; show evidence kinds, graph coverage,
   contradiction ratio, and orphan-claim count.
6. Call `reproscope_render_report` with the three analysis artifact paths and the graph artifact path.
7. Open the generated `reproscope_report.md` and show the executive summary, metric table, graph summary, rubric,
   upstream artifact inventory, and direct-parent lineage.
8. Briefly open `report_manifest.json` and show the Markdown file hash without exposing local credentials.
9. Open the final `run_manifest.json` and show the completed status, status history, and output inventory.

If the recording remains readable within the target duration, add a short second call to `reproscope_extract_claims`
for `examples/sample_isac_paper.md` with `domain_profile="auto"`. Show the activation, Schema 1.21, registry hashes,
simulation evidence level, and `affects_score=false`. Do not present the experimental profile as calibrated or as a
separate score.

## Paste-ready Client Prompt

Paste the following into CodeBuddy or Visual Studio Code after connecting the final 0.15.0 wheel. Use the repository
relative paths exactly as written and keep the returned artifact paths for the next call:

```text
请使用当前已连接的 hy3-reproscope MCP 服务，对仓库内 examples/ 的合成材料完成一次真实 Tool 验收。按顺序调用：
1) reproscope_extract_claims(paper_paths=["examples/sample_paper.md"]);
2) reproscope_compare_results(paper_paths=["examples/sample_paper.md"], result_paths=["examples/sample_results.csv", "examples/sample_train.log"], claims_artifact_path=<上一步 extract_claims.json>);
3) reproscope_score_paper(claims_artifact_path=<extract_claims.json>, comparison_artifact_path=<compare_results.json>);
4) reproscope_build_evidence_graph(claims_artifact_path=<extract_claims.json>, comparison_artifact_path=<compare_results.json>, score_artifact_path=<reliability_score.json>);
5) reproscope_render_report(claims_artifact_path=<extract_claims.json>, comparison_artifact_path=<compare_results.json>, score_artifact_path=<reliability_score.json>, graph_artifact_path=<evidence_graph.json>);
6) reproscope_extract_solution_profile(solution_paths=["examples/sample_solution.md"]);
7) reproscope_assess_transfer(solution_paths=["examples/sample_solution.md"], target_context_paths=["examples/sample_target_context.md"], solution_profile_artifact_path=<solution_profile.json>);
8) reproscope_build_transfer_graph(solution_profile_artifact_path=<solution_profile.json>, transfer_assessment_artifact_path=<transfer_assessment.json>);
9) reproscope_render_transfer_report(solution_profile_artifact_path=<solution_profile.json>, transfer_assessment_artifact_path=<transfer_assessment.json>, transfer_graph_artifact_path=<transfer_graph.json>);
10) reproscope_audit_repository(repository_path=".");
请在结果中显示每次调用的 run_id、Schema 1.21、completed 状态、artifact 相对路径和 content/payload hash；确认论文 accuracy reproduced_value=0.876、sample_count=5、absolute_delta=-0.034，迁移 overall_score、feasibility_band 和 graph_validated=true。不要显示 API key、Authorization header、.env、用户名或私有路径。
```

For the ISAC follow-up, call `reproscope_extract_claims` on `examples/sample_isac_paper.md` with
`domain_profile="isac_phy"`, then repeat with `domain_profile="auto"`; call `domain_profile="auto"` on
`examples/sample_radar_note.md` as the negative case. Confirm explicit and positive-auto effective profile
`isac_phy`, negative-auto effective profile `generic`, and `affects_score=false`.

For the transfer graph check, read the JSON object returned by
`reproscope_build_transfer_graph` (or its `transfer_graph.json` artifact) and verify the **top-level** field
`graph_validated` is the JSON boolean `true`. Do not infer this from `metrics` or from the artifact path. The
`reproscope_render_transfer_report` response and its `transfer_report_manifest.json` also expose
`graph_validated=true` when a validated graph is supplied; the generated Markdown contains the literal marker
`graph_validated=true` for clients that only render text. A report call with a structurally valid but unmarked
graph is rejected and must be rerun from `reproscope_build_transfer_graph`.

## Recording Checklist

- Crop out the API key and unrelated local files.
- Keep the MCP tool success indicator visible.
- Show at least one `source_id@locator` citation.
- Show one `deterministically_derived` reproduction-result node.
- Show the generated report path.
- Show the generated manifest path.
- Show one completed run lifecycle without displaying private source contents.
- Confirm the captured Server version is 0.15.0 and the artifact Schema is 1.21.
- Confirm ten-tool discovery and the actual call come from the same installed candidate.
- The selected final media is `docs/assets/demo-0.15.0-codebuddy-mcp.mp4` (74.66 seconds, 24.3 MiB).
- Link the MP4 from both README files and the PR description. Keep claims bounded to what the recording shows: real
  stdio report calls, artifact validation, and a completed transfer report.
