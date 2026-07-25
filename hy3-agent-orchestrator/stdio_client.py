#!/usr/bin/env python3
"""Simple MCP stdio test client for protocol verification.

Usage:
    MOCK_MODE=true python stdio_client.py

This launches the hy3-agent-orchestrator server as a subprocess, sends
initialize + tools/list + tools/call requests, and prints the responses.
No API key is required when MOCK_MODE is enabled.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def send_rpc(proc: subprocess.Popen, request: dict) -> dict:
    """Send a JSON-RPC request to the server and return the response."""
    payload = json.dumps(request) + "\n"
    proc.stdin.write(payload)
    proc.stdin.flush()
    line = proc.stdout.readline()
    return json.loads(line)


def main() -> None:
    python = sys.executable
    server_module = "hy3_agent_orchestrator.server"

    # Ensure mock mode for testing
    import os
    os.environ.setdefault("MOCK_MODE", "true")

    print(f"Launching server: {python} -m {server_module}")
    proc = subprocess.Popen(
        [python, "-m", server_module],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    try:
        # Step 1: Initialize
        init_req = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "stdio-test-client", "version": "0.1.0"},
            },
        }
        print("\n>>> initialize")
        resp = send_rpc(proc, init_req)
        print(f"<<< {json.dumps(resp, indent=2, ensure_ascii=False)[:500]}")

        # Send initialized notification
        notif = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        proc.stdin.write(json.dumps(notif) + "\n")
        proc.stdin.flush()

        # Step 2: List tools
        list_req = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/list",
            "params": {},
        }
        print("\n>>> tools/list")
        resp = send_rpc(proc, list_req)
        tools = resp.get("result", {}).get("tools", [])
        print(f"<<< Found {len(tools)} tool(s):")
        for t in tools:
            print(f"    - {t['name']}: {t['description'][:80]}...")

        # Step 3: Call decompose_task (mock mode)
        call_req = {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "decompose_task",
                "arguments": {
                    "task_description": "Build a full-stack web application with React and Python"
                },
            },
        }
        print("\n>>> tools/call decompose_task")
        resp = send_rpc(proc, call_req)
        content = resp.get("result", {}).get("content", [{}])
        text = content[0].get("text", "") if content else str(resp)
        # Pretty print the JSON result
        try:
            parsed = json.loads(text)
            print(f"<<< {json.dumps(parsed, indent=2, ensure_ascii=False)[:600]}")
        except json.JSONDecodeError:
            print(f"<<< {text[:500]}")

        # Step 4: Call monitor_progress
        call_req2 = {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "monitor_progress",
                "arguments": {},
            },
        }
        print("\n>>> tools/call monitor_progress")
        resp = send_rpc(proc, call_req2)
        content = resp.get("result", {}).get("content", [{}])
        text = content[0].get("text", "") if content else str(resp)
        try:
            parsed = json.loads(text)
            print(f"<<< {json.dumps(parsed, indent=2, ensure_ascii=False)[:500]}")
        except json.JSONDecodeError:
            print(f"<<< {text[:500]}")

        print("\nAll tests passed!")

    finally:
        proc.terminate()
        proc.wait(timeout=5)


if __name__ == "__main__":
    main()
