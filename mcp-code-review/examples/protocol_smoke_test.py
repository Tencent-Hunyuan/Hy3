from __future__ import annotations

import asyncio
import os
import sys
import tempfile
from pathlib import Path

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


def _run(command: list[str], cwd: Path) -> None:
    import subprocess

    subprocess.run(command, cwd=cwd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


async def _smoke_test() -> None:
    root = Path(__file__).resolve().parents[1]
    command = str(root / ".venv" / "bin" / "hy3-code-review-mcp")
    if not Path(command).exists():
        command = "hy3-code-review-mcp"

    env = {
        **os.environ,
        "HY3_DRY_RUN": "1",
        "HY3_API_BASE": "http://127.0.0.1:8000/v1",
        "HY3_API_KEY": "EMPTY",
    }

    params = StdioServerParameters(command=command, args=[], env=env, cwd=str(root))
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            init_result = await session.initialize()
            tools_result = await session.list_tools()
            tool_names = [tool.name for tool in tools_result.tools]

            expected = {
                "collect_git_diff",
                "review_diff_with_hy3",
                "explain_review_finding",
                "generate_review_report",
            }
            missing = expected.difference(tool_names)
            if missing:
                raise RuntimeError(f"Missing tools: {sorted(missing)}")

            with tempfile.TemporaryDirectory() as tmp:
                repo = Path(tmp)
                _run(["git", "-c", "init.defaultBranch=main", "init"], repo)
                (repo / "app.py").write_text("print('hello')\n", encoding="utf-8")
                _run(["git", "add", "app.py"], repo)

                diff_result = await session.call_tool(
                    "collect_git_diff",
                    {"repo_path": str(repo), "staged": True},
                )
                diff_text = diff_result.content[0].text

            review_result = await session.call_tool(
                "review_diff_with_hy3",
                {
                    "diff": diff_text,
                    "project_context": "Protocol smoke test repository.",
                    "focus": "runtime errors and missing tests",
                },
            )
            review_text = review_result.content[0].text
            if "[dry-run]" not in review_text:
                raise RuntimeError("Dry-run review did not return the expected marker.")

            print(f"protocol={init_result.protocolVersion}")
            print(f"tools={','.join(tool_names)}")
            print("collect_git_diff=ok")
            print("review_diff_with_hy3=ok")


def main() -> None:
    asyncio.run(_smoke_test())


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"protocol smoke test failed: {exc}", file=sys.stderr)
        raise
