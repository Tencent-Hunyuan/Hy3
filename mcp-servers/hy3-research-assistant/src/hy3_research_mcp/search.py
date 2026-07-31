"""Web search via DuckDuckGo and Wikipedia fallback (no API key required)."""

from __future__ import annotations

import re
import sys
from html import unescape
from urllib.parse import quote_plus

import httpx

USER_AGENT = "hy3-research-assistant-mcp/0.1.0 (+https://github.com/Tencent-Hunyuan/Hy3)"


async def search_web(query: str, max_results: int = 5) -> list[dict[str, str]]:
    """Search the web and return title/snippet/url tuples."""
    try:
        results = await _search_duckduckgo_lite(query, max_results)
        if results:
            return results
    except Exception as exc:
        print(f"[hy3-research-assistant] DuckDuckGo search failed: {exc}", file=sys.stderr)

    try:
        results = await _search_wikipedia(query, max_results)
        if results:
            return results
    except Exception as exc:
        print(f"[hy3-research-assistant] Wikipedia fallback failed: {exc}", file=sys.stderr)

    return []


async def _search_duckduckgo_lite(query: str, max_results: int) -> list[dict[str, str]]:
    url = f"https://lite.duckduckgo.com/lite/?q={quote_plus(query)}"
    headers = {"User-Agent": USER_AGENT}

    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        response = await client.get(url, headers=headers)
        response.raise_for_status()
        return _parse_ddg_lite(response.text, max_results)


async def _search_wikipedia(query: str, max_results: int) -> list[dict[str, str]]:
    """Wikipedia OpenSearch API fallback (works in most regions)."""
    api_url = "https://en.wikipedia.org/w/api.php"
    params = {
        "action": "opensearch",
        "search": query,
        "limit": max_results,
        "namespace": 0,
        "format": "json",
    }
    headers = {"User-Agent": USER_AGENT}

    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(api_url, params=params, headers=headers)
        response.raise_for_status()
        data = response.json()

    if len(data) < 4:
        return []

    titles, descriptions, urls = data[1], data[2], data[3]
    results = []
    for title, desc, href in zip(titles, descriptions, urls):
        results.append({"title": title, "snippet": desc, "url": href})
    return results


def _parse_ddg_lite(html: str, max_results: int) -> list[dict[str, str]]:
    results: list[dict[str, str]] = []

    link_pattern = re.compile(
        r'<a[^>]+class="result-link"[^>]+href="([^"]+)"[^>]*>(.*?)</a>',
        re.IGNORECASE | re.DOTALL,
    )
    snippet_pattern = re.compile(
        r'<td[^>]*class="result-snippet"[^>]*>(.*?)</td>',
        re.IGNORECASE | re.DOTALL,
    )

    links = link_pattern.findall(html)
    snippets = snippet_pattern.findall(html)

    for i, (href, title_html) in enumerate(links[:max_results]):
        title = _strip_html(title_html)
        snippet = _strip_html(snippets[i]) if i < len(snippets) else ""
        results.append({"title": title, "snippet": snippet, "url": unescape(href)})

    if not results:
        fallback = re.findall(
            r'<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>',
            html,
            re.IGNORECASE | re.DOTALL,
        )
        for href, title_html in fallback[:max_results]:
            title = _strip_html(title_html)
            if title and len(title) > 3:
                results.append({"title": title, "snippet": "", "url": unescape(href)})

    return results


def _strip_html(text: str) -> str:
    cleaned = re.sub(r"<[^>]+>", "", text)
    return unescape(cleaned).strip()


def format_search_results(results: list[dict[str, str]]) -> str:
    if not results:
        return "No search results found. Try rephrasing your query or provide context manually."

    lines = []
    for idx, item in enumerate(results, start=1):
        lines.append(f"{idx}. **{item['title']}**")
        if item.get("snippet"):
            lines.append(f"   {item['snippet']}")
        lines.append(f"   URL: {item['url']}")
        lines.append("")
    return "\n".join(lines).strip()
