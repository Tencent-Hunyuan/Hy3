from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from .client import call_hy3
from .content import (
    collect_directory,
    read_structured_data,
    read_text_file,
    search_directory,
)
from .datasources import query_sqlite, web_fetch, web_search

mcp = FastMCP(
    "hy3-mcp",
    instructions=(
        "Portable Hy3 tools for grounded knowledge-base Q&A, repository research, "
        "code review, and structured-data analysis."
    ),
)


@mcp.tool()
async def hy3_answer_text(question: str, input_text: str, task: str = "answer") -> str:
    """Ask Hy3 to answer or summarize a supplied text block.

    Args:
        question: The precise question Hy3 should answer.
        input_text: Source text used as the evidence for the answer.
        task: Task label such as answer, summarize, extract, or classify.
    """
    return await call_hy3(f"Task type: {task}\nQuestion: {question}", context=input_text)


@mcp.tool()
async def hy3_answer_file(path: str, question: str, max_chars: int = 20_000) -> str:
    """Read one local UTF-8 text file and ask Hy3 a grounded question about it.

    Args:
        path: Absolute or client-working-directory-relative file path.
        question: Question that must be answered from the file.
        max_chars: Maximum number of characters sent to Hy3 (1-200000).
    """
    return await call_hy3(question, context=read_text_file(path, max_chars))


@mcp.tool()
async def hy3_answer_directory(
    path: str,
    question: str,
    max_files: int = 10,
    max_chars: int = 40_000,
) -> str:
    """Read a bounded sample of a local directory and ask Hy3 a repository-level question.

    Args:
        path: Directory to inspect recursively.
        question: Repository-level question to answer.
        max_files: Maximum readable files included (1-50).
        max_chars: Maximum combined context characters.
    """
    return await call_hy3(question, context=collect_directory(path, max_files, max_chars))


@mcp.tool()
async def hy3_search_knowledge_base(
    path: str,
    query: str,
    question: str,
    max_results: int = 10,
) -> str:
    """Search a local knowledge base, then let Hy3 synthesize evidence-backed conclusions.

    Args:
        path: Root directory containing the knowledge-base files.
        query: Space-separated keywords used for local lexical retrieval.
        question: Question Hy3 should answer from the retrieved lines.
        max_results: Maximum matching lines included (1-50).
    """
    evidence = search_directory(path, query, max_results)
    return await call_hy3(
        question,
        context=evidence,
        system_prompt=(
            "You are a knowledge-base research assistant. Cite source file names and line numbers "
            "from the supplied evidence. Say clearly when evidence is insufficient."
        ),
    )


@mcp.tool()
async def hy3_review_diff(diff_text: str, focus: str = "correctness, security, and maintainability") -> str:
    """Review a supplied unified Git diff with Hy3 and return prioritized actionable findings.

    Args:
        diff_text: Unified diff text, normally produced by git diff.
        focus: Review priorities, for example correctness, security, performance, or tests.
    """
    if not diff_text.strip():
        raise ValueError("diff_text must not be empty")
    return await call_hy3(
        (
            f"Review focus: {focus}\n"
            "Report only actionable findings. For each finding include severity, affected file/hunk, "
            "reason, and a concrete fix. Finish with missing-test recommendations."
        ),
        context=diff_text[:100_000],
        system_prompt=(
            "You are a rigorous senior code reviewer. Do not invent code outside the supplied diff."
        ),
    )


@mcp.tool()
async def hy3_analyze_data(path: str, question: str, max_rows: int = 200) -> str:
    """Read a local CSV or JSON file and ask Hy3 for analysis and chart recommendations.

    Args:
        path: Path to a .csv or .json file.
        question: Analytical question to answer.
        max_rows: Maximum CSV rows or top-level JSON list items included (1-2000).
    """
    data = read_structured_data(path, max_rows)
    return await call_hy3(
        (
            f"Question: {question}\n"
            "Describe the method, key patterns, caveats, and a suitable chart specification. "
            "Do not claim numerical precision not supported by the supplied rows."
        ),
        context=data,
        system_prompt="You are a careful data analyst. Ground every conclusion in the supplied data sample.",
    )


@mcp.tool()
async def hy3_compare_files(
    first_path: str,
    second_path: str,
    question: str = "What are the important differences?",
    max_chars_per_file: int = 20_000,
) -> str:
    """Compare two local text files with Hy3.

    Args:
        first_path: Path to the first text file.
        second_path: Path to the second text file.
        question: Comparison question or evaluation criteria.
        max_chars_per_file: Character limit read from each file (1-200000).
    """
    context = (
        f"## First file: {first_path}\n{read_text_file(first_path, max_chars_per_file)}\n\n"
        f"## Second file: {second_path}\n{read_text_file(second_path, max_chars_per_file)}"
    )
    return await call_hy3(question, context=context)


# ---------------------------------------------------------------------------
# External data-source tools
# ---------------------------------------------------------------------------


@mcp.tool()
async def hy3_web_search(query: str, question: str, max_results: int = 10) -> str:
    """Search the web via DuckDuckGo, then let Hy3 answer a question from the results.

    Args:
        query: Natural-language search query sent to the search engine.
        question: Question Hy3 should answer using the search results as evidence.
        max_results: Maximum search results included (1-20).
    """
    results = await web_search(query, max_results)
    return await call_hy3(
        question,
        context=results,
        system_prompt=(
            "You are a research assistant answering from web search results. "
            "Base every answer on the supplied search snippets. "
            "Cite source URLs. Say clearly when evidence is insufficient."
        ),
    )


@mcp.tool()
async def hy3_web_fetch(url: str, question: str, max_chars: int = 20_000) -> str:
    """Fetch text content from a public URL and ask Hy3 a question about it.

    Args:
        url: Public http/https URL to fetch.
        question: Question Hy3 should answer from the page content.
        max_chars: Maximum characters extracted from the page (1-100000).
    """
    content = await web_fetch(url, max_chars)
    return await call_hy3(
        question,
        context=content,
        system_prompt=(
            "You are a precise assistant analysing web page content. "
            "Ground every answer in the supplied text. "
            "Mention the source URL. Note any content truncation."
        ),
    )


@mcp.tool()
async def hy3_query_sqlite(db_path: str, question: str, sql: str, max_rows: int = 200) -> str:
    """Execute a read-only SQL query on a SQLite database, then answer a question.

    Args:
        db_path: Path to the .sqlite or .db file.
        question: Question Hy3 should answer from the query results.
        sql: A SELECT (or WITH/EXPLAIN) statement. Write operations are blocked.
        max_rows: Maximum rows returned (1-2000).
    """
    data = query_sqlite(db_path, sql, max_rows)
    return await call_hy3(
        question,
        context=data,
        system_prompt=(
            "You are a data analyst answering from SQL query results. "
            "Base every answer on the supplied rows and columns. "
            "Note when data is truncated. Do not invent numbers outside the results."
        ),
    )
