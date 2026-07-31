"""Web search adapters (external data source #1).

Two providers are supported and selected via SEARCH_PROVIDER:
  - tavily (default): https://docs.tavily.com
  - bocha:            https://open.bochaai.com
Both require SEARCH_API_KEY from the environment.
"""

from __future__ import annotations

from dataclasses import dataclass

import httpx

from .config import Settings

_TAVILY_URL = "https://api.tavily.com/search"
_BOCHA_URL = "https://api.bochaai.com/v1/web-search"


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str

    def to_markdown(self, index: int) -> str:
        return f"[{index}] **{self.title}**\n    {self.url}\n    {self.snippet}"


class SearchError(RuntimeError):
    pass


async def search_web(
    settings: Settings, query: str, max_results: int = 5
) -> list[SearchResult]:
    """Run a web search using the configured provider."""
    if not settings.search_api_key:
        raise SearchError(
            "SEARCH_API_KEY is not set. Get a free key from https://tavily.com "
            "(or https://open.bochaai.com and set SEARCH_PROVIDER=bocha), then add "
            "it to the MCP server env config."
        )
    max_results = max(1, min(int(max_results), 10))
    if settings.search_provider == "bocha":
        return await _search_bocha(settings, query, max_results)
    return await _search_tavily(settings, query, max_results)


async def _search_tavily(
    settings: Settings, query: str, max_results: int
) -> list[SearchResult]:
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            _TAVILY_URL,
            json={
                "api_key": settings.search_api_key,
                "query": query,
                "max_results": max_results,
                "search_depth": "basic",
            },
        )
        _raise_for_status(resp, "Tavily")
        data = resp.json()
    return [
        SearchResult(
            title=item.get("title", ""),
            url=item.get("url", ""),
            snippet=(item.get("content", "") or "")[:500],
        )
        for item in data.get("results", [])
    ]


async def _search_bocha(
    settings: Settings, query: str, max_results: int
) -> list[SearchResult]:
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            _BOCHA_URL,
            headers={"Authorization": f"Bearer {settings.search_api_key}"},
            json={"query": query, "count": max_results, "summary": True},
        )
        _raise_for_status(resp, "Bocha")
        data = resp.json()
    pages = (data.get("data", {}).get("webPages", {}) or {}).get("value", []) or []
    return [
        SearchResult(
            title=item.get("name", ""),
            url=item.get("url", ""),
            snippet=(item.get("summary") or item.get("snippet") or "")[:500],
        )
        for item in pages
    ]


def _raise_for_status(resp: httpx.Response, provider: str) -> None:
    if resp.status_code == 401 or resp.status_code == 403:
        raise SearchError(
            f"{provider} rejected the API key (HTTP {resp.status_code}). "
            "Check SEARCH_API_KEY."
        )
    if resp.status_code >= 400:
        raise SearchError(
            f"{provider} search failed: HTTP {resp.status_code} {resp.text[:200]}"
        )
