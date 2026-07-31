"""End-to-end validation of hy3-research-mcp against TWO distinct MCP clients.

Client A: official MCP Python SDK stdio client  (what CodeBuddy/WorkBuddy/Cline use)
Client B: a hand-rolled minimal JSON-RPC stdio client (protocol-level proof)

Both spawn the server over stdio, initialize, list tools, and call a tool,
proving the server is usable from any compliant MCP client.

Run with the server environment sourced (.env) so HY3_BASE_URL etc. are present.
"""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import time


def _spawn():
    env = dict(os.environ)
    return subprocess.Popen(
        [sys.executable, "-m", "hy3_research_mcp.server"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        env=env,
    )


# ----------------------------- Client B: raw JSON-RPC -----------------------------
def _send(proc, obj):
    proc.stdin.write((json.dumps(obj) + "\n").encode())
    proc.stdin.flush()


def _read_msg(proc):
    while True:
        line = proc.stdout.readline()
        if not line:
            time.sleep(0.15)
            continue
        line = line.strip()
        if not line:
            continue
        try:
            return json.loads(line)
        except json.JSONDecodeError:
            continue


def run_raw_client() -> None:
    print("\n=== Client B: hand-rolled JSON-RPC stdio client ===")
    proc = _spawn()
    try:
        _send(proc, {
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                       "clientInfo": {"name": "raw-validator", "version": "1.0"}},
        })
        while True:
            m = _read_msg(proc)
            if m.get("id") == 1:
                assert "result" in m, f"initialize failed: {m}"
                break
        _send(proc, {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})
        _send(proc, {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        while True:
            m = _read_msg(proc)
            if m.get("id") == 2:
                tools = m["result"]["tools"]
                break
        names = [t["name"] for t in tools]
        print("  tools discovered:", names)
        assert names == ["web_search", "deep_research", "analyze_document", "review_code"], names
        _send(proc, {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                     "params": {"name": "web_search",
                                "arguments": {"query": "Hy3 mixture of experts", "max_results": 2}}})
        while True:
            m = _read_msg(proc)
            if m.get("id") == 3:
                content = m["result"]["content"]
                break
        text = content[0]["text"] if content else ""
        print("  web_search returned", len(text), "chars; preview:", text[:80].replace("\n", " "))
        print("  PASS: raw JSON-RPC client drove the server successfully.")
    finally:
        proc.terminate()


# ----------------------------- Client A: MCP SDK -----------------------------
async def run_sdk_client() -> None:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    print("\n=== Client A: official MCP Python SDK stdio client ===")
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "hy3_research_mcp.server"],
        env=dict(os.environ),
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            names = [t.name for t in tools.tools]
            print("  tools discovered:", names)
            assert names == ["web_search", "deep_research", "analyze_document", "review_code"], names
            res = await session.call_tool(
                "analyze_document",
                {"file_path": "examples/sample.md",
                 "question": "How many experts does Hy3 activate per token?",
                 "reasoning": "no_think"},
            )
            text = res.content[0].text if res.content else ""
            print("  analyze_document returned", len(text), "chars; preview:", text[:80].replace("\n", " "))
            print("  PASS: MCP SDK client drove the server successfully.")


def main() -> None:
    run_raw_client()
    asyncio.run(run_sdk_client())
    print("\nALL CLIENT VALIDATIONS PASSED.")


if __name__ == "__main__":
    main()
