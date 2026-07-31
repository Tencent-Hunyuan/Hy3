"""Simulate exactly how Trae/WorkBuddy will launch the server:
a specific interpreter running the module from a FOREIGN cwd, with HY3_ENV_FILE
pointing at the .env. Verifies init + tools/list + a real tool call work.
"""
from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys

PY = sys.argv[1]
ENV_FILE = sys.argv[2]
FOREIGN_CWD = sys.argv[3] if len(sys.argv) > 3 else os.path.expanduser("~")


async def main() -> None:
    env = dict(os.environ)
    env["HY3_ENV_FILE"] = ENV_FILE
    proc = subprocess.Popen(
        [PY, "-m", "hy3_research_mcp.server"],
        cwd=FOREIGN_CWD,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )
    loop = asyncio.get_event_loop()

    def send(obj):
        proc.stdin.write((json.dumps(obj) + "\n").encode())
        proc.stdin.flush()

    def rl():
        return proc.stdout.readline()

    send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
          "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                     "clientInfo": {"name": "trae-check", "version": "1"}}})
    while True:
        line = await loop.run_in_executor(None, rl)
        if not line:
            print("STDERR:", proc.stderr.read().decode(errors="replace")[:800]); return
        m = json.loads(line)
        if m.get("id") == 1:
            assert "result" in m, m
            break
    send({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})
    send({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    while True:
        m = json.loads(await loop.run_in_executor(None, rl))
        if m.get("id") == 2:
            names = [t["name"] for t in m["result"]["tools"]]
            break
    print("TOOLS:", names)
    send({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
          "params": {"name": "analyze_document",
                     "arguments": {"file_path": os.path.join(os.path.dirname(PY), "..", "..", "examples", "sample.md"),
                                   "question": "Hy3 每个 token 激活几个专家？", "reasoning": "no_think"}}})
    while True:
        m = json.loads(await loop.run_in_executor(None, rl))
        if m.get("id") == 3:
            txt = m.get("result", {}).get("content", [{}])[0].get("text", "")
            print("ANSWER:", txt[:200].replace("\n", " "))
            break
    proc.terminate()
    print("PROBE_TRAE PASS")


asyncio.run(main())
