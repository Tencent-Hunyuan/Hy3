from __future__ import annotations

from typing import Annotated

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from hy3_data_analysis_mcp.core import (
    Reasoning,
    describe_charts_with_hy3 as describe_charts_core,
    generate_business_report as generate_report_core,
    interpret_metrics_with_hy3 as interpret_metrics_core,
)
from hy3_data_analysis_mcp.datasets import inspect_dataset as inspect_dataset_core
from hy3_data_analysis_mcp.metrics import (
    Aggregation,
    Frequency,
    analyze_segment_associations as analyze_associations_core,
    calculate_business_metrics as calculate_metrics_core,
)


mcp = FastMCP("hy3-data-analysis")
server = mcp


@mcp.tool(
    description=(
        "Load a CSV or JSON business dataset from an allowed local path, infer its schema, "
        "report data quality, and return a dataset_id for later analysis tools."
    )
)
def inspect_dataset(
    file_path: Annotated[
        str,
        Field(
            description=(
                "Absolute or working-directory-relative CSV/JSON path. The resolved path must be "
                "inside DATA_ANALYSIS_ALLOWED_ROOTS."
            )
        ),
    ],
    format: Annotated[
        str,
        Field(description="Input format: auto, csv, or json."),
    ] = "auto",
    encoding: Annotated[
        str,
        Field(description="Text encoding used to read the file, such as utf-8-sig or gb18030."),
    ] = "utf-8-sig",
    max_rows: Annotated[
        int,
        Field(description="Maximum records accepted from this file.", ge=1, le=100_000),
    ] = 100_000,
    include_sample_values: Annotated[
        bool,
        Field(description="Whether to include up to three raw sample values per column in the profile."),
    ] = False,
) -> str:
    return inspect_dataset_core(
        file_path=file_path,
        format=format,
        encoding=encoding,
        max_rows=max_rows,
        include_sample_values=include_sample_values,
    )


@mcp.tool(
    description=(
        "Calculate reproducible business metrics: quantity, group share, period-over-period and "
        "year-over-year change, linear trend, and coefficient-of-variation volatility."
    )
)
def calculate_business_metrics(
    dataset_id: Annotated[
        str,
        Field(description="Dataset identifier returned by inspect_dataset in the same server session."),
    ],
    aggregation: Annotated[
        Aggregation,
        Field(description="Metric aggregation: count, distinct_count, sum, or average."),
    ] = "count",
    entity_column: Annotated[
        str,
        Field(description="Entity identifier column required for distinct_count, such as order_id."),
    ] = "",
    measure_column: Annotated[
        str,
        Field(description="Numeric column required for sum or average, such as revenue."),
    ] = "",
    group_by: Annotated[
        str,
        Field(description="Optional comma-separated categorical columns used for quantity and share."),
    ] = "",
    date_column: Annotated[
        str,
        Field(description="Optional date column used for comparison, trend, and volatility."),
    ] = "",
    frequency: Annotated[
        Frequency,
        Field(description="Time-series frequency: day, week, month, quarter, or year."),
    ] = "month",
    filters_json: Annotated[
        str,
        Field(
            description=(
                'Optional equality filters as JSON, for example {"region":"East"} or '
                '{"channel":["Online","Retail"]}.'
            )
        ),
    ] = "",
    start_date: Annotated[
        str,
        Field(description="Optional inclusive lower date bound, preferably YYYY-MM-DD."),
    ] = "",
    end_date: Annotated[
        str,
        Field(description="Optional inclusive upper date bound, preferably YYYY-MM-DD."),
    ] = "",
    fill_missing_periods: Annotated[
        bool,
        Field(description="Fill missing additive periods with zero; averages remain null."),
    ] = True,
    top_n: Annotated[
        int,
        Field(description="Maximum ranked groups returned.", ge=1, le=100),
    ] = 20,
) -> str:
    return calculate_metrics_core(
        dataset_id=dataset_id,
        aggregation=aggregation,
        entity_column=entity_column,
        measure_column=measure_column,
        group_by=group_by,
        date_column=date_column,
        frequency=frequency,
        filters_json=filters_json,
        start_date=start_date,
        end_date=end_date,
        fill_missing_periods=fill_missing_periods,
        top_n=top_n,
    )


@mcp.tool(
    description=(
        "Calculate TGI between two categorical dimensions, with sample sizes, baseline shares, "
        "coverage, and explicit warnings that association does not imply causality."
    )
)
def analyze_segment_associations(
    dataset_id: Annotated[
        str,
        Field(description="Dataset identifier returned by inspect_dataset in the same server session."),
    ],
    dimension_a: Annotated[
        str,
        Field(description="Segment dimension, such as region, customer_type, or channel."),
    ],
    dimension_b: Annotated[
        str,
        Field(description="Category tested inside each segment, such as product or campaign."),
    ],
    entity_column: Annotated[
        str,
        Field(description="Optional entity identifier used to deduplicate repeated segment-category pairs."),
    ] = "",
    weight_column: Annotated[
        str,
        Field(
            description=(
                "Optional non-negative numeric weight for aggregated rows, such as ticket_count. "
                "Cannot be combined with entity_column."
            )
        ),
    ] = "",
    filters_json: Annotated[
        str,
        Field(description="Optional equality filters encoded as a JSON object."),
    ] = "",
    min_cell_count: Annotated[
        int,
        Field(description="Minimum pair count required for a TGI result.", ge=1),
    ] = 3,
    min_cell_share_pct: Annotated[
        float,
        Field(description="Minimum pair share of the baseline universe, as a percentage.", ge=0, le=100),
    ] = 0.0,
    tgi_threshold: Annotated[
        float,
        Field(description="TGI value used to flag strong over-indexing; 100 means baseline.", ge=0),
    ] = 150.0,
    top_n: Annotated[
        int,
        Field(description="Maximum associations returned in each ranking.", ge=1, le=100),
    ] = 20,
) -> str:
    return analyze_associations_core(
        dataset_id=dataset_id,
        dimension_a=dimension_a,
        dimension_b=dimension_b,
        entity_column=entity_column,
        weight_column=weight_column,
        filters_json=filters_json,
        min_cell_count=min_cell_count,
        min_cell_share_pct=min_cell_share_pct,
        tgi_threshold=tgi_threshold,
        top_n=top_n,
    )


@mcp.tool(
    description=(
        "Ask Hy3 to explain deterministic metric JSON as facts, inferences, limitations, "
        "recommended actions, and follow-up questions without inventing numbers."
    )
)
def interpret_metrics_with_hy3(
    metrics_json: Annotated[
        str,
        Field(description="JSON returned by calculate_business_metrics, optionally combined with TGI JSON."),
    ],
    business_context: Annotated[
        str,
        Field(description="Optional business model, market, product, or decision context."),
    ] = "",
    analysis_goal: Annotated[
        str,
        Field(description="Question or decision the analysis should support."),
    ] = "",
    reasoning: Annotated[
        Reasoning,
        Field(description="Hy3 reasoning effort: no_think, low, or high."),
    ] = "high",
) -> str:
    return interpret_metrics_core(
        metrics_json=metrics_json,
        business_context=business_context,
        analysis_goal=analysis_goal,
        reasoning=reasoning,
    )


@mcp.tool(
    description=(
        "Ask Hy3 to convert deterministic metrics into practical chart specifications and "
        "plain-language chart descriptions without rendering or inventing data."
    )
)
def describe_charts_with_hy3(
    metrics_json: Annotated[
        str,
        Field(description="JSON returned by calculate_business_metrics, optionally combined with TGI JSON."),
    ],
    analysis_goal: Annotated[
        str,
        Field(description="Question or message the charts should communicate."),
    ] = "",
    audience: Annotated[
        str,
        Field(description="Intended audience, such as executives, operators, or analysts."),
    ] = "business stakeholder",
    max_charts: Annotated[
        int,
        Field(description="Maximum chart specifications to return.", ge=1, le=8),
    ] = 4,
    reasoning: Annotated[
        Reasoning,
        Field(description="Hy3 reasoning effort: no_think, low, or high."),
    ] = "low",
) -> str:
    return describe_charts_core(
        metrics_json=metrics_json,
        analysis_goal=analysis_goal,
        audience=audience,
        max_charts=max_charts,
        reasoning=reasoning,
    )


@mcp.tool(
    description=(
        "Run the complete workflow from a CSV/JSON file through deterministic metrics, optional TGI, "
        "and a Hy3-generated Markdown business report."
    )
)
def generate_business_report(
    file_path: Annotated[
        str,
        Field(description="CSV or JSON path allowed by DATA_ANALYSIS_ALLOWED_ROOTS."),
    ],
    aggregation: Annotated[
        Aggregation,
        Field(description="Metric aggregation: count, distinct_count, sum, or average."),
    ] = "count",
    entity_column: Annotated[
        str,
        Field(description="Entity identifier required for distinct_count."),
    ] = "",
    measure_column: Annotated[
        str,
        Field(description="Numeric measure required for sum or average."),
    ] = "",
    group_by: Annotated[
        str,
        Field(description="Optional comma-separated dimensions used for group quantity and share."),
    ] = "",
    date_column: Annotated[
        str,
        Field(description="Optional date column used for time metrics."),
    ] = "",
    frequency: Annotated[
        Frequency,
        Field(description="Time-series frequency: day, week, month, quarter, or year."),
    ] = "month",
    filters_json: Annotated[
        str,
        Field(description="Optional equality filters encoded as a JSON object."),
    ] = "",
    start_date: Annotated[
        str,
        Field(description="Optional inclusive lower date bound."),
    ] = "",
    end_date: Annotated[
        str,
        Field(description="Optional inclusive upper date bound."),
    ] = "",
    dimension_a: Annotated[
        str,
        Field(description="Optional first categorical dimension; provide with dimension_b to add TGI."),
    ] = "",
    dimension_b: Annotated[
        str,
        Field(description="Optional second categorical dimension; provide with dimension_a to add TGI."),
    ] = "",
    tgi_weight_column: Annotated[
        str,
        Field(description="Optional numeric weight used by TGI when each row is already aggregated."),
    ] = "",
    business_context: Annotated[
        str,
        Field(description="Optional business context used by Hy3."),
    ] = "",
    analysis_goal: Annotated[
        str,
        Field(description="Decision or question the report should address."),
    ] = "",
    reasoning: Annotated[
        Reasoning,
        Field(description="Hy3 reasoning effort: no_think, low, or high."),
    ] = "high",
) -> str:
    return generate_report_core(
        file_path=file_path,
        aggregation=aggregation,
        entity_column=entity_column,
        measure_column=measure_column,
        group_by=group_by,
        date_column=date_column,
        frequency=frequency,
        filters_json=filters_json,
        start_date=start_date,
        end_date=end_date,
        dimension_a=dimension_a,
        dimension_b=dimension_b,
        tgi_weight_column=tgi_weight_column,
        business_context=business_context,
        analysis_goal=analysis_goal,
        reasoning=reasoning,
    )


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
