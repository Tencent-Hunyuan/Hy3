"""FastMCP stdio server exposing local population data tools."""

from __future__ import annotations

import logging
import sys
from functools import lru_cache
from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from .data_loader import PopulationDataCatalog
from .hy3_client import Hy3Client
from .settings import Hy3Settings
from .tools.analysis import (
    analyze_population_trend_with_hy3,
    compare_population_regions_with_hy3,
)
from .tools.local import list_population_datasets as _list_population_datasets
from .tools.local import query_population_data as _query_population_data

logger = logging.getLogger(__name__)
mcp = FastMCP("hy3-population")


@lru_cache(maxsize=1)
def get_catalog() -> PopulationDataCatalog:
    """Load the read-only catalog once per server process."""

    return PopulationDataCatalog()


@lru_cache(maxsize=1)
def get_hy3_client() -> Hy3Client:
    """Create the Hy3 client lazily so local tools work without an API key."""

    return Hy3Client(Hy3Settings())


@mcp.tool()
def list_population_datasets(
    metric: Annotated[
        str | None,
        Field(description="Optional canonical metric name, such as urban_share."),
    ] = None,
    region: Annotated[
        str | None,
        Field(description="Optional Chinese region name, such as 广东 or 全国."),
    ] = None,
) -> dict[str, Any]:
    """Discover available population metrics, regions, years, and source notes.

    This local tool does not require a Hy3 API key.
    """

    return _list_population_datasets(get_catalog(), metric=metric, region=region)


@mcp.tool()
def query_population_data(
    regions: Annotated[
        list[str],
        Field(min_length=1, max_length=10, description="One to ten Chinese region names."),
    ],
    metrics: Annotated[
        list[str],
        Field(min_length=1, max_length=8, description="Canonical metric names to return."),
    ],
    start_year: Annotated[int, Field(description="Inclusive first data year.")],
    end_year: Annotated[int, Field(description="Inclusive last data year.")],
    series_type: Annotated[
        str | None,
        Field(
            description=(
                "Optional source series: yearbook_snapshot or urbanization_revised_series."
            )
        ),
    ] = None,
    limit: Annotated[
        int,
        Field(ge=1, le=1000, description="Maximum number of records to return."),
    ] = 200,
) -> dict[str, Any]:
    """Query canonical observations with units, provenance, and missing-year metadata.

    This local tool does not require a Hy3 API key.
    """

    return _query_population_data(
        get_catalog(),
        regions=regions,
        metrics=metrics,
        start_year=start_year,
        end_year=end_year,
        series_type=series_type,
        limit=limit,
    )


@mcp.tool(name="compare_population_regions")
async def compare_population_regions_tool(
    regions: Annotated[
        list[str],
        Field(min_length=2, max_length=10, description="Two to ten Chinese region names."),
    ],
    metrics: Annotated[
        list[str],
        Field(min_length=1, max_length=5, description="Population metrics to compare."),
    ],
    year: Annotated[int, Field(description="Data year to compare.")],
    focus: Annotated[
        str | None,
        Field(description="Optional analysis focus, limited to 500 characters."),
    ] = None,
    reasoning_effort: Annotated[
        str | None,
        Field(description="Hy3 reasoning effort: no_think, low, medium, or high."),
    ] = None,
    series_type: Annotated[
        str | None,
        Field(description="Optional source series selection."),
    ] = None,
) -> dict[str, Any]:
    """Compare population metrics across regions using local statistics and Hy3 analysis."""

    return await compare_population_regions_with_hy3(
        get_catalog(),
        get_hy3_client(),
        regions=regions,
        metrics=metrics,
        year=year,
        focus=focus,
        reasoning_effort=reasoning_effort,
        series_type=series_type,
    )


@mcp.tool(name="analyze_population_trend")
async def analyze_population_trend_tool(
    region: Annotated[str, Field(description="One Chinese region name.")],
    metrics: Annotated[
        list[str],
        Field(min_length=1, max_length=5, description="Population metrics to analyze."),
    ],
    start_year: Annotated[int, Field(description="Inclusive first data year.")],
    end_year: Annotated[int, Field(description="Inclusive last data year.")],
    question: Annotated[
        str | None,
        Field(description="Optional analysis question, limited to 500 characters."),
    ] = None,
    chart_type: Annotated[
        str,
        Field(description="Chart type: auto, line, or bar."),
    ] = "auto",
    reasoning_effort: Annotated[
        str | None,
        Field(description="Hy3 reasoning effort: no_think, low, medium, or high."),
    ] = None,
    series_type: Annotated[
        str | None,
        Field(description="Optional source series selection."),
    ] = None,
) -> dict[str, Any]:
    """Analyze a region's population trend and return Hy3 conclusions plus chart data."""

    return await analyze_population_trend_with_hy3(
        get_catalog(),
        get_hy3_client(),
        region=region,
        metrics=metrics,
        start_year=start_year,
        end_year=end_year,
        question=question,
        chart_type=chart_type,
        reasoning_effort=reasoning_effort,
        series_type=series_type,
    )


def main() -> None:
    """Run the MCP server over stdio; logs must never be written to stdout."""

    logging.basicConfig(stream=sys.stderr, level=logging.INFO)
    logger.info("Hy3 population MCP server starting on stdio")
    mcp.run()


if __name__ == "__main__":
    main()
