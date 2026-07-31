"""hy3-research-mcp MCP server (stdio transport).

Exposes 4 tools backed by the Hy3 model:
  - web_search:       pure web retrieval (no LLM)
  - deep_research:    search + Hy3 analysis + cited conclusions
  - analyze_document: local file parsing + Hy3 Q&A
  - review_code:      git diff + Hy3 code review

All logging goes to stderr; stdout is reserved for MCP JSON-RPC.
"""

from __future__ import annotations

import json
import logging
import os
import sys
from typing import Annotated, Literal

try:
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:
    from mcp.server.fastmcp import FastMCP
from pydantic import Field

from .config import Settings
from .documents import DocumentError, read_document
from .hy3_client import Hy3Client
from .search import SearchError, search_web

# Load secrets from a local .env instead of embedding them in the MCP client
# config. Resolution order (first hit wins); existing process env vars (e.g.
# injected by the client) are never overridden:
#   1. explicit file path in HY3_ENV_FILE
#   2. walk upward from the directory the client launched the server in
#   3. ~/.config/hy3-research-mcp/.env  and  ~/.hy3-research-mcp.env
try:
    from pathlib import Path as _Path

    from dotenv import load_dotenv

    _loaded = False
    _env_file = os.environ.get("HY3_ENV_FILE")
    if _env_file:
        _env_path = _Path(_env_file).expanduser()
        if _env_path.is_file():
            load_dotenv(_env_path)
            _loaded = True
    if not _loaded:
        from dotenv import find_dotenv

        _dotenv_path = find_dotenv(usecwd=True)
        if _dotenv_path:
            load_dotenv(_dotenv_path)
            _loaded = True
    if not _loaded:
        for _cand in (
            _Path.home() / ".config" / "hy3-research-mcp" / ".env",
            _Path.home() / ".hy3-research-mcp.env",
        ):
            if _cand.is_file():
                load_dotenv(_cand)
                _loaded = True
                break
except ImportError:
    pass

logging.basicConfig(
    level=logging.INFO,
    stream=sys.stderr,
    format="[%(name)s] %(levelname)s %(message)s",
)
logger = logging.getLogger("hy3-research-mcp")

settings = Settings.from_env()
mcp = FastMCP(
    "hy3-research",
    instructions=(
        "Research assistant powered by the Hy3 model. Use deep_research for "
        "open questions that need web evidence, analyze_document for questions "
        "about a local file, review_code for git diff review, and web_search "
        "for raw retrieval without analysis."
    ),
)

_hy3: Hy3Client | None = None


def _client() -> Hy3Client:
    global _hy3
    if _hy3 is None:
        _hy3 = Hy3Client(settings)
    return _hy3


@mcp.tool()
async def web_search(
    query: Annotated[str, Field(description="Search query keywords or a question")],
    max_results: Annotated[
        int, Field(description="Number of results to return (1-10)", ge=1, le=10)
    ] = 5,
) -> str:
    """Search the web and return a list of results (title, URL, snippet).

    This tool does NOT call the Hy3 model; it is a raw retrieval tool.
    Use deep_research instead if you want analyzed, cited conclusions.
    """
    if (err := _config_error()):
        return err
    try:
        results = await search_web(settings, query, max_results)
    except SearchError as err:
        return f"Search failed: {err}"
    if not results:
        return f"No results found for: {query}"
    payload = [
        {"index": i, "title": r.title, "url": r.url, "snippet": r.snippet}
        for i, r in enumerate(results, start=1)
    ]
    return json.dumps(payload, ensure_ascii=False, indent=2)


@mcp.tool()
async def deep_research(
    topic: Annotated[
        str, Field(description="Research topic or question to investigate")
    ],
    depth: Annotated[
        Literal["quick", "deep"],
        Field(
            description=(
                "quick = fast answer with light reasoning; "
                "deep = thorough chain-of-thought analysis (slower)"
            )
        ),
    ] = "deep",
    max_sources: Annotated[
        int, Field(description="Max number of web sources to gather (1-10)", ge=1, le=10)
    ] = 5,
) -> str:
    """Run web research on a topic: search the web, then have Hy3 analyze the
    sources and produce a structured markdown report with numbered citations.

    Requires SEARCH_API_KEY. The report contains: key findings, evidence with
    [n] citations, an overall conclusion, and the reference list.
    """
    if (err := _config_error()):
        return err
    try:
        results = await search_web(settings, topic, max_sources)
    except SearchError as err:
        return f"Research aborted, search failed: {err}"
    if not results:
        return f"Research aborted: no web sources found for: {topic}"

    sources_block = "\n\n".join(r.to_markdown(i) for i, r in enumerate(results, 1))
    system = (
        "You are a rigorous research analyst. Base every claim strictly on the "
        "numbered sources provided. Cite sources inline as [1], [2], etc. If the "
        "sources do not contain enough evidence for a claim, say so explicitly "
        "instead of guessing. Answer in the same language as the user's topic."
    )
    user = (
        f"Research topic: {topic}\n\n"
        f"Web sources:\n{sources_block}\n\n"
        "Write a markdown research report with sections: "
        "## Key findings, ## Evidence & analysis, ## Conclusion, ## References. "
        "In References list each source as [n] title - URL."
    )
    effort = "high" if depth == "deep" else "low"
    answer = await _client().chat(system, user, reasoning_effort=effort)
    return answer


@mcp.tool()
async def analyze_document(
    file_path: Annotated[
        str,
        Field(
            description=(
                "Absolute path to a local file (.txt/.md/.json/.csv/.diff/"
                ".pdf/code files, etc.)"
            )
        ),
    ],
    question: Annotated[
        str, Field(description="Question to answer based on the document content")
    ],
    reasoning: Annotated[
        Literal["no_think", "low", "high"],
        Field(
            description=(
                "Hy3 reasoning effort: no_think = fastest direct answer, "
                "high = deep reasoning for complex analysis"
            )
        ),
    ] = "no_think",
) -> str:
    """Answer a question grounded in a local document.

    Reads and parses the file (UTF-8/GBK text, or PDF when the pdf extra is
    installed), then asks Hy3 to answer strictly from the document content.
    States clearly when the document does not contain the answer.
    """
    if (err := _config_error()):
        return err
    try:
        content, truncated = read_document(file_path, settings.max_context_chars)
    except DocumentError as err:
        return f"Document error: {err}"

    note = (
        "\n\n(Note: the document was truncated to fit the context window; "
        "the answer is based on the beginning of the file.)"
        if truncated
        else ""
    )
    system = (
        "You answer questions strictly based on the provided document. Quote "
        "short relevant passages as evidence. If the document does not contain "
        "the answer, say exactly that - do not use outside knowledge without "
        "flagging it. Answer in the same language as the question."
    )
    user = (
        f"Document ({file_path}):\n<document>\n{content}\n</document>\n\n"
        f"Question: {question}"
    )
    answer = await _client().chat(system, user, reasoning_effort=reasoning)
    return answer + note


@mcp.tool()
async def review_code(
    diff: Annotated[
        str,
        Field(
            description=(
                "Unified diff text (output of git diff). Leave empty and set "
                "diff_file instead when the diff is stored in a file."
            )
        ),
    ] = "",
    diff_file: Annotated[
        str,
        Field(
            description=(
                "Absolute path to a .diff/.patch file. Used when 'diff' is empty."
            )
        ),
    ] = "",
    focus: Annotated[
        Literal["all", "security", "performance", "style", "correctness"],
        Field(description="Review focus area"),
    ] = "all",
) -> str:
    """Review a code diff with Hy3 deep reasoning and return structured
    review comments grouped by severity (blocker / major / minor / nit),
    each with file location, explanation, and a concrete fix suggestion.

    Provide the diff either inline via 'diff' or via 'diff_file'.
    """
    if (err := _config_error()):
        return err
    diff_text = diff.strip()
    if not diff_text and diff_file:
        try:
            diff_text, _ = read_document(diff_file, settings.max_context_chars)
        except DocumentError as err:
            return f"Cannot read diff file: {err}"
    if not diff_text:
        return "No diff provided. Pass the diff text or a diff_file path."

    focus_hint = (
        "Review all aspects: correctness, security, performance, readability."
        if focus == "all"
        else f"Focus primarily on {focus} issues."
    )
    system = (
        "You are a senior code reviewer. Review the unified diff hunk by hunk. "
        f"{focus_hint} Output markdown with sections: ## Summary, ## Findings. "
        "Group findings by severity (Blocker / Major / Minor / Nit). For each "
        "finding give: file & line reference from the diff, what is wrong, why "
        "it matters, and a concrete suggested fix (code when helpful). If the "
        "diff looks good, say so briefly. Answer in the same language as any "
        "comments/text in the diff, defaulting to Chinese."
    )
    user = f"Please review this diff:\n```diff\n{diff_text}\n```"
    answer = await _client().chat(system, user, reasoning_effort="high")
    return answer


def _config_error() -> str | None:
    """Return a human-readable configuration error, or None when ready to run.

    Used for lazy validation: the server always starts (so clients can connect
    and list tools), but Hy3-backed tools fail with a clear message when the
    required secrets are missing.
    """
    if not settings.hy3_base_url:
        return (
            "hy3-research-mcp is not configured: HY3_BASE_URL is empty.\n"
            "  Create a `.env` next to this server (or set HY3_ENV_FILE) with:\n"
            "    HY3_BASE_URL=https://your-hy3-endpoint/v1\n"
            "    HY3_API_KEY=your-key\n"
            "  See README.md for details."
        )
    if not settings.hy3_api_key or settings.hy3_api_key == "EMPTY":
        return (
            "hy3-research-mcp is not configured: HY3_API_KEY is empty.\n"
            "  Add HY3_API_KEY to your `.env` (see README.md)."
        )
    return None


def main() -> None:
    """Entry point for the hy3-research-mcp console script (stdio mode)."""
    logger.info(
        "Starting hy3-research-mcp (model=%s, endpoint=%s, search=%s)",
        settings.hy3_model,
        settings.hy3_base_url or "<unset>",
        settings.search_provider,
    )
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
