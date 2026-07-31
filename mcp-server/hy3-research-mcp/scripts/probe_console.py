"""Probe a bare MCP server command over stdio.

Usage: python probe_console.py <command> [arg ...]
Spawns the command, initializes, lists tools, and makes one tool call to prove
the server is usable and does not crash (lazy validation returns a string even
when credentials/network are unavailable).

This exercises the exact invocation used by the delivered mcp.json
(command "hy3-research-mcp", no env block).
"""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys


async def main() -> None:
    cmd = sys.argv[1:] or [sys.executable, "-m", "hy3_research_mcp.server"]
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    loop = asyncio.get_event_loop()

    def send(obj: dict) -> None:
        proc.stdin.write((json.dumps(obj) + "\n").encode())
        proc.stdin.flush()

    def readline() -> bytes:
        return proc.stdout.readline()

    send({
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05", "capabilities": {},
            "clientInfo": {"name": "probe-console", "version": "1.0"},
        },
    })
    while True:
        line = await loop.run_in_executor(None, readline)
        if not line:
            raise RuntimeError("server closed stdout during initialize")
        msg = json.loads(line)
        if msg.get("id") == 1:
            assert "result" in msg, f"initialize failed: {msg}"
            break

    send({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})
    send({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    tools = None
    while True:
        line = await loop.run_in_executor(None, readline)
        msg = json.loads(line)
        if msg.get("id") == 2:
            tools = msg["result"]["tools"]
            break
    names = [t["name"] for t in tools]
    print("TOOLS:", names)
    assert names == ["web_search", "deep_research", "analyze_document", "review_code"], names

    # One tool call proves the server does not crash and returns a string even
    # if credentials/network are unavailable (lazy validation path).
    send({
        "jsonrpc": "2.0", "id": 3, "method": "tools/call",
        "params": {"name": "web_search", "arguments": {"query": "Hy3", "max_results": 1}},
    })
    result_text = ""
    while True:
        line = await loop.run_in_executor(None, readline)
        if not line:
            break
        msg = json.loads(line)
        if msg.get("id") == 3:
            content = msg.get("result", {}).get("content", [])
            result_text = content[0]["text"] if content else ""
            break
    print("TOOL CALL returned", len(result_text), "chars")
    print("PREVIEW:", result_text[:160].replace("\n", " "))
    assert result_text.strip(), "tool call returned empty content"

    proc.terminate()
    print("PROBE PASS: bare command starts, lists 4 tools, handles a tool call.")


if __name__ == "__main__":
    asyncio.run(main())
