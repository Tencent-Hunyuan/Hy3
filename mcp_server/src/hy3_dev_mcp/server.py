"""MCP server entry point."""

from __future__ import annotations

import logging
import sys

from mcp.server.fastmcp import FastMCP

from hy3_dev_mcp.features.constrained_implementation.handler import (
    register_constrained_implementation,
)
from hy3_dev_mcp.features.code_change_review.handler import (
    register_code_change_review,
)
from hy3_dev_mcp.features.deep_research.handler import register_deep_research


def create_server() -> FastMCP:
    """Create the single MCP server and register available tool workflows."""
    server = FastMCP(
        name="Hy3 Developer Assistant",
        instructions=(
            "Use deep_research for evidence-backed current documentation research. "
            "Use implement_with_constraints to compile a code-change contract, then "
            "wait for explicit confirmation before any project file is changed. "
            "Use review_code_changes after an existing Git diff is ready for "
            "read-only risk review."
        ),
    )
    register_deep_research(server)
    register_constrained_implementation(server)
    register_code_change_review(server)
    return server


def main() -> None:
    """Start the server with the stdio transport required by MCP clients."""
    logging.basicConfig(
        level=logging.INFO,
        stream=sys.stderr,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    create_server().run(transport="stdio")


if __name__ == "__main__":
    main()
