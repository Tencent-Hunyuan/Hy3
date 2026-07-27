"""Hy3 Data Analyst — FastMCP server (stdio transport).

Exposes six tools:

Deterministic data tools (no LLM, local files only):
  * load_dataset      — load a CSV/JSON file and return its schema
  * list_datasets     — list datasets loaded this session
  * profile_dataset   — full descriptive statistics
  * query_dataset     — safe groupby / aggregate / filter

Hy3-powered reasoning tools (call the Hy3 API):
  * analyze_data      — grounded written analysis of a dataset
  * describe_chart    — chart recommendations + a Vega-Lite spec

Run with `hy3-data-analyst` or `python -m hy3_data_analyst`.
"""

import json
from typing import Annotated, Any, Optional

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from . import analysis
from .config import load_config
from .data_store import DataStore, DataStoreError
from .hy3_client import Hy3Client, Hy3Error

CONFIG = load_config()
STORE = DataStore(CONFIG)
HY3 = Hy3Client(CONFIG)

mcp = FastMCP("hy3-data-analyst")


ANALYST_SYSTEM = (
    "You are a meticulous senior data analyst. You are given a user question and "
    "a JSON block of statistics computed from a dataset (schema, per-column "
    "stats, top categories, correlations, and a few sample rows). Write a clear, "
    "well-structured analysis that answers the question. Ground EVERY quantitative "
    "claim in the provided statistics and cite the concrete numbers you use. Call "
    "out trends, outliers, and likely drivers, and finish with actionable "
    "recommendations. If the statistics are insufficient to answer part of the "
    "question, say so explicitly instead of guessing. Do not fabricate columns or "
    "values that are not present."
)

CHART_SYSTEM = (
    "You are a data visualization expert. Given a dataset's computed statistics, "
    "recommend the most insightful chart(s) for the stated intent. For each chart "
    "give a title, the chart type, the column-to-encoding mapping (x, y, color, "
    "etc.), and one sentence on the insight it reveals. Only use columns that "
    "exist in the statistics. Then output a single best Vega-Lite v5 specification "
    "in one ```json code block, using the real column names. Do not invent data."
)


@mcp.tool()
def load_dataset(
    path: Annotated[
        str,
        Field(description="Local filesystem path to a .csv/.tsv/.json/.jsonl/.parquet file."),
    ],
    format: Annotated[
        str,
        Field(
            description="File format: 'auto' (infer from extension, default), "
            "'csv', 'tsv', 'json', 'jsonl', or 'parquet'."
        ),
    ] = "auto",
    name: Annotated[
        Optional[str],
        Field(description="Optional friendly dataset id for later reference. Defaults to the file name."),
    ] = None,
) -> dict:
    """Load a local CSV/JSON dataset into memory and return its schema summary.

    Registers the dataset under a returned `dataset_id` that you can pass to
    profile_dataset, query_dataset, analyze_data, and describe_chart so the file
    is not re-read. Reading is local-only and size/row limited.
    """
    try:
        dataset = STORE.load(path, fmt=format, name=name)
    except DataStoreError as exc:
        return {"error": str(exc)}
    return {
        "dataset_id": dataset.dataset_id,
        "name": dataset.name,
        "path": dataset.path,
        "truncated": dataset.truncated,
        **analysis.schema_summary(dataset.df),
    }


@mcp.tool()
def list_datasets() -> dict:
    """List the datasets currently loaded in this session with basic schema info."""
    return {
        "datasets": [
            {
                "dataset_id": d.dataset_id,
                "name": d.name,
                "path": d.path,
                "rows": int(len(d.df)),
                "columns": list(d.df.columns),
            }
            for d in STORE.list()
        ]
    }


@mcp.tool()
def profile_dataset(
    dataset_id: Annotated[
        Optional[str],
        Field(description="Id returned by load_dataset. Provide this OR `path`."),
    ] = None,
    path: Annotated[
        Optional[str],
        Field(description="Local file path to load on the fly if no dataset_id is given."),
    ] = None,
) -> dict:
    """Compute deterministic descriptive statistics for a dataset.

    Returns per-column dtype/null/unique counts, numeric describe() stats, the
    top categorical values, and a numeric correlation matrix. No LLM is used.
    """
    try:
        dataset = STORE.resolve(dataset_id, path)
    except DataStoreError as exc:
        return {"error": str(exc)}
    return {"dataset_id": dataset.dataset_id, **analysis.profile(dataset.df)}


@mcp.tool()
def query_dataset(
    dataset_id: Annotated[
        Optional[str], Field(description="Id from load_dataset. Provide this OR `path`.")
    ] = None,
    path: Annotated[
        Optional[str], Field(description="Local file path to load on the fly if no dataset_id.")
    ] = None,
    group_by: Annotated[
        Optional[list[str]],
        Field(description="Columns to group by. Empty/omitted for a whole-dataset aggregate."),
    ] = None,
    metric: Annotated[
        Optional[str],
        Field(description="Numeric column to aggregate. Omit (with agg='count') to count rows."),
    ] = None,
    agg: Annotated[
        str,
        Field(description="Aggregation: sum, mean, median, min, max, count, std, var, or nunique."),
    ] = "sum",
    filters: Annotated[
        Optional[list[dict[str, Any]]],
        Field(
            description='Row filters. Each is {"column": str, "op": one of '
            '"==,!=,>,>=,<,<=,in,not_in,contains", "value": any}.'
        ),
    ] = None,
    limit: Annotated[int, Field(description="Max result rows to return (default 50).")] = 50,
) -> dict:
    """Run a safe groupby / aggregate / filter query over a dataset.

    No arbitrary code is executed — only whitelisted aggregations and filter
    operators. Great for pulling exact numbers (e.g. total revenue by region).
    """
    try:
        dataset = STORE.resolve(dataset_id, path)
        result = analysis.aggregate(dataset.df, group_by, metric, agg, filters, limit)
    except (DataStoreError, ValueError) as exc:
        return {"error": str(exc)}
    return {"dataset_id": dataset.dataset_id, **result}


@mcp.tool()
def analyze_data(
    question: Annotated[
        str, Field(description="The analytical question or goal, in natural language.")
    ],
    dataset_id: Annotated[
        Optional[str], Field(description="Id from load_dataset. Provide this OR `path`.")
    ] = None,
    path: Annotated[
        Optional[str], Field(description="Local file path to load on the fly if no dataset_id.")
    ] = None,
    focus_columns: Annotated[
        Optional[list[str]],
        Field(description="Optional subset of columns to focus the analysis on."),
    ] = None,
) -> str:
    """Analyze a dataset with the Hy3 model and return a grounded written analysis.

    Computes a compact statistical profile (schema, stats, correlations, sample
    rows) and asks Hy3 (reasoning_effort=high by default) to explain trends,
    anomalies, likely drivers, and recommendations — grounded strictly in the
    computed statistics. Requires HY3_API_KEY.
    """
    try:
        dataset = STORE.resolve(dataset_id, path)
    except DataStoreError as exc:
        return f"Error: {exc}"

    summary = analysis.compact_summary(dataset.df, focus_columns=focus_columns)
    user = (
        f"Dataset name: {dataset.name}\n"
        f"Question: {question}\n\n"
        f"Computed statistics (JSON):\n{json.dumps(summary, ensure_ascii=False)}\n\n"
        "Write the analysis now, grounding every claim in the statistics above."
    )
    try:
        return HY3.chat(ANALYST_SYSTEM, user)
    except Hy3Error as exc:
        return f"Error calling Hy3: {exc}"


@mcp.tool()
def describe_chart(
    dataset_id: Annotated[
        Optional[str], Field(description="Id from load_dataset. Provide this OR `path`.")
    ] = None,
    path: Annotated[
        Optional[str], Field(description="Local file path to load on the fly if no dataset_id.")
    ] = None,
    intent: Annotated[
        Optional[str],
        Field(description="What you want to visualize, e.g. 'revenue trend over time by region'."),
    ] = None,
    columns: Annotated[
        Optional[list[str]],
        Field(description="Optional columns to prioritize in the recommendation."),
    ] = None,
) -> str:
    """Recommend chart(s) for a dataset with Hy3 and return a Vega-Lite spec.

    Grounds the recommendation in the dataset's column types and statistics, then
    returns human-readable chart descriptions plus a single Vega-Lite v5 spec you
    can render directly. Requires HY3_API_KEY.
    """
    try:
        dataset = STORE.resolve(dataset_id, path)
    except DataStoreError as exc:
        return f"Error: {exc}"

    summary = analysis.compact_summary(dataset.df, focus_columns=columns, sample_rows=3)
    user = (
        f"Dataset name: {dataset.name}\n"
        f"Visualization intent: {intent or 'suggest the most insightful charts'}\n\n"
        f"Computed statistics (JSON):\n{json.dumps(summary, ensure_ascii=False)}\n\n"
        "Recommend 1-3 charts, then output one best Vega-Lite v5 spec."
    )
    try:
        return HY3.chat(CHART_SYSTEM, user)
    except Hy3Error as exc:
        return f"Error calling Hy3: {exc}"


def main() -> None:
    """Console-script entry point: run the MCP server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
