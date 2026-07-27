from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


EXPECTED_TOOLS = {
    "inspect_dataset",
    "calculate_business_metrics",
    "analyze_segment_associations",
    "interpret_metrics_with_hy3",
    "describe_charts_with_hy3",
    "generate_business_report",
}


def _text(result) -> str:
    return result.content[0].text


async def _smoke_test() -> None:
    root = Path(__file__).resolve().parents[1]
    sample = root / "examples" / "sample_sales.csv"
    command = str(root / "scripts" / "run.sh")
    args: list[str] = []

    env = {
        **os.environ,
        "HY3_DRY_RUN": "1",
        "HY3_API_KEY": "EMPTY",
        "DATA_ANALYSIS_ALLOWED_ROOTS": str(root / "examples"),
        "DATA_ANALYSIS_ENV_FILE": "/dev/null",
        "HY3_TOKEN_FILE": "/dev/null",
    }
    params = StdioServerParameters(command=command, args=args, env=env, cwd=str(root))

    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            init_result = await session.initialize()
            listed = await session.list_tools()
            tool_names = {tool.name for tool in listed.tools}
            if tool_names != EXPECTED_TOOLS:
                raise RuntimeError(
                    f"Expected exactly {sorted(EXPECTED_TOOLS)}, received {sorted(tool_names)}"
                )
            for tool in listed.tools:
                if not tool.description:
                    raise RuntimeError(f"{tool.name} has no tool description")
                properties = tool.inputSchema.get("properties", {})
                missing_descriptions = [
                    name for name, schema in properties.items() if not schema.get("description")
                ]
                if missing_descriptions:
                    raise RuntimeError(
                        f"{tool.name} has parameters without descriptions: {missing_descriptions}"
                    )

            inspected = await session.call_tool("inspect_dataset", {"file_path": str(sample)})
            if inspected.isError:
                raise RuntimeError(_text(inspected))
            dataset_id = json.loads(_text(inspected))["dataset_id"]

            calculated = await session.call_tool(
                "calculate_business_metrics",
                {
                    "dataset_id": dataset_id,
                    "aggregation": "sum",
                    "measure_column": "revenue",
                    "group_by": "region",
                    "date_column": "order_date",
                },
            )
            if calculated.isError:
                raise RuntimeError(_text(calculated))
            metric_payload = json.loads(_text(calculated))
            if metric_payload["quantity"]["value"] != 55190.0:
                raise RuntimeError("calculate_business_metrics returned an unexpected revenue total")

            tgi = await session.call_tool(
                "analyze_segment_associations",
                {
                    "dataset_id": dataset_id,
                    "dimension_a": "region",
                    "dimension_b": "product",
                    "entity_column": "order_id",
                    "min_cell_count": 2,
                },
            )
            if tgi.isError or not json.loads(_text(tgi))["high_tgi_associations"]:
                raise RuntimeError("analyze_segment_associations returned no results")

            for tool_name, arguments in [
                ("interpret_metrics_with_hy3", {"metrics_json": _text(calculated)}),
                ("describe_charts_with_hy3", {"metrics_json": _text(calculated)}),
                (
                    "generate_business_report",
                    {
                        "file_path": str(sample),
                        "aggregation": "sum",
                        "measure_column": "revenue",
                        "group_by": "region",
                        "date_column": "order_date",
                    },
                ),
            ]:
                result = await session.call_tool(tool_name, arguments)
                if result.isError or "[dry-run]" not in _text(result):
                    raise RuntimeError(f"{tool_name} did not return a dry-run result")

            print(f"protocol={init_result.protocolVersion}")
            print(f"tools={','.join(sorted(tool_names))}")
            print("tool_descriptions=ok")
            print("parameter_descriptions=ok")
            print("csv_load=ok")
            print("deterministic_metrics=ok")
            print("tgi=ok")
            print("hy3_dry_run_tools=ok")


def main() -> None:
    asyncio.run(_smoke_test())


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"protocol smoke test failed: {exc}", file=sys.stderr)
        raise
