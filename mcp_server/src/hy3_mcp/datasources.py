"""Read-only web and SQLite data-source integrations."""

from __future__ import annotations

import asyncio
import base64
import ipaddress
import json
import os
import re
import socket
import sqlite3
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, quote_plus, urljoin, urlparse

import httpx

_HEADERS = {
    # Bing serves a challenge page to some highly specific browser fingerprints.
    "User-Agent": "Mozilla/5.0",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}
_MAX_WEB_RESPONSE_BYTES = 5_000_000
_MAX_REDIRECTS = 5
_SUPPORTED_CONTENT_TYPES = (
    "text/",
    "application/json",
    "application/ld+json",
    "application/xhtml+xml",
    "application/xml",
)


def _clean_text(raw: str) -> str:
    clean = re.sub(r"<[^>]*>", " ", raw)
    return re.sub(r"\s+", " ", unescape(clean)).strip()


def _decode_bing_url(raw_url: str) -> str:
    """Decode Bing's `u=a1<base64>` redirect parameter when present."""
    url = unescape(raw_url)
    encoded = parse_qs(urlparse(url).query).get("u", [""])[0]
    if not encoded.startswith("a1"):
        return url
    payload = encoded[2:]
    try:
        padding = "=" * (-len(payload) % 4)
        decoded = base64.urlsafe_b64decode(payload + padding).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        return url
    return decoded if decoded.startswith(("http://", "https://")) else url


async def _tavily_search(query: str, max_results: int, api_key: str) -> list[dict[str, str]]:
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                "https://api.tavily.com/search",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "query": query,
                    "search_depth": "basic",
                    "max_results": max_results,
                    "include_answer": False,
                    "include_raw_content": False,
                },
            )
            response.raise_for_status()
    except httpx.HTTPError as exc:
        raise RuntimeError(f"Tavily search request failed: {exc}") from exc

    results = response.json().get("results") or []
    return [
        {
            "title": str(item.get("title") or "")[:300],
            "url": str(item.get("url") or "")[:2_000],
            "snippet": str(item.get("content") or "")[:1_000],
        }
        for item in results[:max_results]
        if item.get("title") and item.get("url")
    ]


async def _bing_search(query: str, max_results: int) -> list[dict[str, str]]:
    url = f"https://www.bing.com/search?q={quote_plus(query)}&count={max_results}"
    try:
        async with httpx.AsyncClient(timeout=30, follow_redirects=True, headers=_HEADERS) as client:
            response = await client.get(url)
            response.raise_for_status()
    except httpx.HTTPError as exc:
        raise RuntimeError(f"Bing search request failed: {exc}") from exc

    blocks = re.findall(
        r'<li[^>]*class="[^"]*\bb_algo\b[^"]*"[^>]*>(.*?)</li>',
        response.text,
        flags=re.DOTALL | re.IGNORECASE,
    )
    results: list[dict[str, str]] = []
    for block in blocks:
        heading = re.search(
            r'<h2[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
            block,
            flags=re.DOTALL | re.IGNORECASE,
        )
        if not heading:
            continue
        snippet_match = re.search(
            r"<p[^>]*>(.*?)</p>",
            block,
            flags=re.DOTALL | re.IGNORECASE,
        )
        title = _clean_text(heading.group(2))
        result_url = _decode_bing_url(heading.group(1))
        snippet = _clean_text(snippet_match.group(1)) if snippet_match else ""
        if title and result_url.startswith(("http://", "https://")):
            results.append(
                {"title": title[:300], "url": result_url[:2_000], "snippet": snippet[:1_000]}
            )
        if len(results) >= max_results:
            break
    return results


async def web_search(query: str, max_results: int = 10) -> str:
    """Search with Tavily when configured, otherwise use a no-key Bing fallback."""
    query = query.strip()
    if not query:
        raise ValueError("query must not be empty")
    if not 1 <= max_results <= 20:
        raise ValueError("max_results must be between 1 and 20")

    tavily_key = os.getenv("TAVILY_API_KEY", "").strip()
    provider = "tavily" if tavily_key else "bing"
    results = (
        await _tavily_search(query, max_results, tavily_key)
        if tavily_key
        else await _bing_search(query, max_results)
    )
    if not results:
        raise RuntimeError(
            f"{provider.title()} returned no parseable results. "
            "Try another query or configure TAVILY_API_KEY for API-based search."
        )
    return json.dumps(
        {"query": query, "provider": provider, "results": results},
        ensure_ascii=False,
        indent=2,
    )


async def _validate_public_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("URL must be an absolute http:// or https:// URL")
    if parsed.username or parsed.password:
        raise ValueError("URLs containing credentials are not allowed")

    try:
        address_info = await asyncio.to_thread(
            socket.getaddrinfo,
            parsed.hostname,
            parsed.port or (443 if parsed.scheme == "https" else 80),
            type=socket.SOCK_STREAM,
        )
    except socket.gaierror as exc:
        raise ValueError(f"Unable to resolve URL host: {parsed.hostname}") from exc

    for item in address_info:
        address = ipaddress.ip_address(item[4][0])
        if not address.is_global:
            raise ValueError(f"URL resolves to a non-public address: {address}")


async def _fetch_with_safe_redirects(url: str) -> httpx.Response:
    current_url = url
    async with httpx.AsyncClient(timeout=30, headers=_HEADERS) as client:
        for _ in range(_MAX_REDIRECTS + 1):
            await _validate_public_url(current_url)
            try:
                response = await client.get(current_url, follow_redirects=False)
                response.raise_for_status()
            except httpx.HTTPError as exc:
                raise RuntimeError(f"Web fetch failed for {current_url}: {exc}") from exc

            if response.is_redirect:
                location = response.headers.get("location")
                if not location:
                    raise RuntimeError("Web fetch received a redirect without a Location header")
                current_url = urljoin(current_url, location)
                continue
            if len(response.content) > _MAX_WEB_RESPONSE_BYTES:
                raise ValueError("Web response exceeds the 5 MB safety limit")
            return response
    raise RuntimeError(f"Web fetch exceeded the {_MAX_REDIRECTS}-redirect limit")


async def web_fetch(url: str, max_chars: int = 20_000) -> str:
    """Fetch readable text from a public URL with SSRF and size protections."""
    if not 1 <= max_chars <= 100_000:
        raise ValueError("max_chars must be between 1 and 100000")

    response = await _fetch_with_safe_redirects(url)
    content_type = response.headers.get("content-type", "unknown").lower()
    if not content_type.startswith(_SUPPORTED_CONTENT_TYPES):
        raise ValueError(f"Unsupported web content type: {content_type}")

    text = response.text
    if "html" in content_type:
        text = re.sub(
            r"<(script|style|noscript|svg)[^>]*>.*?</\1>",
            " ",
            text,
            flags=re.DOTALL | re.IGNORECASE,
        )
        text = _clean_text(text)
    else:
        text = re.sub(r"\s+", " ", text).strip()

    if not text:
        raise RuntimeError("No readable text content found at the URL")
    suffix = "\n... [truncated]" if len(text) > max_chars else ""
    return json.dumps(
        {
            "url": str(response.url),
            "content_type": content_type,
            "text": text[:max_chars] + suffix,
        },
        ensure_ascii=False,
    )


_ALLOWED_SQL_PREFIX = re.compile(
    r"^\s*(?:--[^\n]*\n|/\*.*?\*/\s*)*(?:SELECT\b|WITH\b|EXPLAIN\s+(?:QUERY\s+PLAN\s+)?SELECT\b)",
    re.IGNORECASE | re.DOTALL,
)
_DENIED_SQLITE_ACTIONS = {
    sqlite3.SQLITE_INSERT,
    sqlite3.SQLITE_UPDATE,
    sqlite3.SQLITE_DELETE,
    sqlite3.SQLITE_CREATE_INDEX,
    sqlite3.SQLITE_CREATE_TABLE,
    sqlite3.SQLITE_CREATE_TEMP_INDEX,
    sqlite3.SQLITE_CREATE_TEMP_TABLE,
    sqlite3.SQLITE_CREATE_TEMP_TRIGGER,
    sqlite3.SQLITE_CREATE_TEMP_VIEW,
    sqlite3.SQLITE_CREATE_TRIGGER,
    sqlite3.SQLITE_CREATE_VIEW,
    sqlite3.SQLITE_DROP_INDEX,
    sqlite3.SQLITE_DROP_TABLE,
    sqlite3.SQLITE_DROP_TEMP_INDEX,
    sqlite3.SQLITE_DROP_TEMP_TABLE,
    sqlite3.SQLITE_DROP_TEMP_TRIGGER,
    sqlite3.SQLITE_DROP_TEMP_VIEW,
    sqlite3.SQLITE_DROP_TRIGGER,
    sqlite3.SQLITE_DROP_VIEW,
    sqlite3.SQLITE_ALTER_TABLE,
    sqlite3.SQLITE_ATTACH,
    sqlite3.SQLITE_DETACH,
    sqlite3.SQLITE_PRAGMA,
}


def _read_only_authorizer(
    action: int,
    _arg1: str | None,
    _arg2: str | None,
    _database: str | None,
    _trigger: str | None,
) -> int:
    return sqlite3.SQLITE_DENY if action in _DENIED_SQLITE_ACTIONS else sqlite3.SQLITE_OK


def query_sqlite(db_path: str, sql: str, max_rows: int = 200) -> str:
    """Execute one authorized read-only SQLite SELECT/CTE query."""
    sql = sql.strip()
    if not sql:
        raise ValueError("SQL query must not be empty")
    if not 1 <= max_rows <= 2_000:
        raise ValueError("max_rows must be between 1 and 2000")
    if not _ALLOWED_SQL_PREFIX.match(sql):
        raise ValueError("Only read-only SELECT, WITH, or EXPLAIN SELECT queries are allowed")

    resolved = Path(db_path).expanduser().resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"Database file not found: {resolved}")

    connection = sqlite3.connect(f"{resolved.as_uri()}?mode=ro", uri=True, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.set_authorizer(_read_only_authorizer)
    try:
        cursor = connection.execute(sql)
        rows = cursor.fetchmany(max_rows + 1)
        columns = [description[0] for description in cursor.description] if cursor.description else []
        truncated = len(rows) > max_rows
        data = [[row[index] for index in range(len(columns))] for row in rows[:max_rows]]
        return json.dumps(
            {
                "database": str(resolved),
                "columns": columns,
                "rows": data,
                "row_count": len(data),
                "truncated": truncated,
            },
            ensure_ascii=False,
            default=_json_default,
        )
    except sqlite3.Error as exc:
        raise ValueError(f"SQLite query failed: {exc}") from exc
    finally:
        connection.close()


def _json_default(value: Any) -> str:
    if isinstance(value, bytes):
        return value.hex()
    return str(value)
