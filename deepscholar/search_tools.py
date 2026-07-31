"""Search & retrieval tools: arXiv API, optional SearXNG web search, page fetch.

Free/open endpoints only; no paid API keys required.
"""

from __future__ import annotations

import urllib.parse
from dataclasses import dataclass

import feedparser
import httpx

try:
    import trafilatura
except ImportError:  # pragma: no cover
    trafilatura = None

ARXIV_API = "http://export.arxiv.org/api/query"
UA = "DeepScholar/0.1 (personal research assistant)"


@dataclass
class SearchHit:
    title: str
    url: str
    snippet: str
    origin: str  # "arxiv" | "web"


def arxiv_search(query: str, max_results: int = 25, timeout: int = 30) -> list[SearchHit]:
    params = {
        "search_query": query,
        "start": 0,
        "max_results": max_results,
        "sortBy": "relevance",
    }
    url = f"{ARXIV_API}?{urllib.parse.urlencode(params)}"
    resp = httpx.get(url, timeout=timeout, headers={"User-Agent": UA}, follow_redirects=True)
    resp.raise_for_status()
    feed = feedparser.parse(resp.text)
    hits = []
    for e in feed.entries:
        abs_url = e.get("id", "")
        hits.append(
            SearchHit(
                title=e.get("title", "").replace("\n", " ").strip(),
                url=abs_url,
                snippet=e.get("summary", "").replace("\n", " ").strip()[:800],
                origin="arxiv",
            )
        )
    return hits


def web_search(query: str, searxng_url: str, max_results: int = 10, timeout: int = 30) -> list[SearchHit]:
    """Generic web search through a SearXNG instance (optional)."""
    if not searxng_url:
        return []
    resp = httpx.get(
        searxng_url.rstrip("/") + "/search",
        params={"q": query, "format": "json"},
        timeout=timeout,
        headers={"User-Agent": UA},
        follow_redirects=True,
    )
    resp.raise_for_status()
    data = resp.json()
    hits = []
    for r in data.get("results", [])[:max_results]:
        hits.append(
            SearchHit(
                title=r.get("title", ""),
                url=r.get("url", ""),
                snippet=r.get("content", "")[:800],
                origin="web",
            )
        )
    return hits


def fetch_page(url: str, timeout: int = 30, max_chars: int = 40000) -> str:
    """Fetch a URL and extract readable text. For arXiv abs pages, prefer HTML full text."""
    candidates = [url]
    if "arxiv.org/abs/" in url:
        arxiv_id = url.rsplit("/abs/", 1)[1]
        candidates = [f"https://arxiv.org/html/{arxiv_id}", url]

    last_err: Exception | None = None
    for u in candidates:
        try:
            resp = httpx.get(u, timeout=timeout, headers={"User-Agent": UA}, follow_redirects=True)
            resp.raise_for_status()
            html = resp.text
            text = None
            if trafilatura is not None:
                text = trafilatura.extract(html, include_comments=False, include_tables=True)
            if not text:
                text = _strip_tags(html)
            text = text.strip()
            if text:
                return text[:max_chars]
        except Exception as e:  # noqa: BLE001
            last_err = e
            continue
    raise RuntimeError(f"fetch failed for {url}: {last_err}")


def _strip_tags(html: str) -> str:
    import re

    html = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", html)
    text = re.sub(r"(?s)<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", text)
