# Demo script — record this into `demo.gif` / a short video

Goal: show a real MCP client calling the Hy3 Data Analyst server end-to-end on
`examples/sample_sales.csv`. Do this once in **CodeBuddy/WorkBuddy** and once in
**Cursor** (two different clients, as the issue requires).

## 0. Prep (once)

```bash
export HY3_API_KEY=YOUR_KEY          # never hardcode this in configs
# optional: keep file reads inside this repo
export HY3_DATA_DIR="$(pwd)"
```

Confirm the server starts and lists its tools with the MCP Inspector (no key needed
for the deterministic tools):

```bash
npx @modelcontextprotocol/inspector uvx --from . hy3-data-analyst
```

You should see six tools: `load_dataset`, `list_datasets`, `profile_dataset`,
`query_dataset`, `analyze_data`, `describe_chart`.

## 1. Recording steps (same script in each client)

1. Open the client with the `hy3-data-analyst` MCP server configured (see README).
2. Show the tool list so viewers see the server is connected.
3. Type this single prompt (it exercises multiple tools):

   > Load the file `examples/sample_sales.csv`, then analyze the monthly revenue
   > trend and tell me the top products and regions. Finally, recommend a chart
   > for the revenue trend.

4. Watch the client call, in order:
   - `load_dataset(path="examples/sample_sales.csv")` → schema summary
   - `query_dataset(group_by=["region"], metric="revenue", agg="sum")` (optional, for exact totals)
   - `analyze_data(question="monthly revenue trend, top products and regions", path=...)` → written analysis
   - `describe_chart(intent="monthly revenue trend", path=...)` → chart + Vega-Lite spec
5. Show the final grounded analysis and the Vega-Lite JSON in the chat.

## 2. Minimal single-tool demo (for the required CodeBuddy runnable example)

> Use `load_dataset` on `examples/sample_sales.csv`, then `analyze_data` with the
> question: "Which product has the best profit margin (revenue minus cost)?"

Expected: the model uses the computed stats and answers with concrete numbers,
noting it derives margin from `revenue` and `cost`.

## 3. Save the recording

Save the screen capture as `docs/demo.gif` (and/or a short `.mp4`) and it will be
referenced from the top-level `README.md`.
