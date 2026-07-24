from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


EXPECTED_TOOLS = {
    "load_messages",
    "triage_messages_with_hy3",
    "extract_action_items_with_hy3",
    "draft_replies_with_hy3",
    "generate_inbox_digest_with_hy3",
}


async def _smoke_test() -> None:
    root = Path(__file__).resolve().parents[1]
    command = str(root / ".venv" / "bin" / "hy3-message-assistant-mcp")
    if not Path(command).exists():
        command = "hy3-message-assistant-mcp"

    env = {
        **os.environ,
        "HY3_DRY_RUN": "1",
        "HY3_API_KEY": "EMPTY",
        "MESSAGE_ASSISTANT_ALLOWED_ROOTS": str(root),
    }
    params = StdioServerParameters(command=command, args=[], env=env, cwd=str(root))

    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            init_result = await session.initialize()
            listed = await session.list_tools()
            tool_names = {tool.name for tool in listed.tools}
            missing = EXPECTED_TOOLS.difference(tool_names)
            if missing:
                raise RuntimeError(f"Missing tools: {sorted(missing)}")
            for tool in listed.tools:
                if not tool.description:
                    raise RuntimeError(f"{tool.name} has no tool description")
                properties = tool.inputSchema.get("properties", {})
                missing_parameter_descriptions = [
                    name for name, schema in properties.items() if not schema.get("description")
                ]
                if missing_parameter_descriptions:
                    raise RuntimeError(
                        f"{tool.name} has parameters without descriptions: {missing_parameter_descriptions}"
                    )

            loaded = await session.call_tool(
                "load_messages",
                {"source_path": str(root / "examples" / "sample_messages.json")},
            )
            if loaded.isError:
                raise RuntimeError(loaded.content[0].text)
            messages_json = loaded.content[0].text

            for tool_name, arguments in [
                (
                    "triage_messages_with_hy3",
                    {"messages_json": messages_json, "user_context": "MCP protocol smoke test"},
                ),
                ("extract_action_items_with_hy3", {"messages_json": messages_json}),
                ("draft_replies_with_hy3", {"messages_json": messages_json}),
                ("generate_inbox_digest_with_hy3", {"messages_json": messages_json}),
            ]:
                result = await session.call_tool(tool_name, arguments)
                if result.isError or "[dry-run]" not in result.content[0].text:
                    raise RuntimeError(f"{tool_name} did not return a dry-run result")

            print(f"protocol={init_result.protocolVersion}")
            print(f"tools={','.join(sorted(tool_names))}")
            print("tool_descriptions=ok")
            print("parameter_descriptions=ok")
            print("load_messages=ok")
            print("hy3_tools=ok")


def main() -> None:
    asyncio.run(_smoke_test())


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"protocol smoke test failed: {exc}", file=sys.stderr)
        raise
