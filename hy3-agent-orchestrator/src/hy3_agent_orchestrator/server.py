"""MCP Server entry point. Run with: hy3-agent-orchestrator or python -m hy3_agent_orchestrator.server"""

import logging

from .tools import mcp

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
