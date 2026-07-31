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
- Export GIF or MP4 at readable resolution; keep the repository GIF reasonably small.
- Add the final media under `docs/assets/` and embed it in both README files.
