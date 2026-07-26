import asyncio

from ddgs import DDGS

from .models import SearchResponse, SearchResult


async def search_web(
    query: str,
    max_results: int = 5,
    region: str = "cn-zh",
) -> SearchResponse:
    query = query.strip()
    if not query:
        raise ValueError("query cannot be empty")

    limit = max(1, min(max_results, 10))

    try:
        raw_results = await asyncio.to_thread(
            DDGS(timeout=10).text,
            query,
            region=region,
            safesearch="moderate",
            max_results=limit,
        )
    except Exception as exc:
        raise RuntimeError("Web search failed") from exc

    results = [
        SearchResult(
            source_id=f"S{index}",
            title=str(item.get("title", "")),
            url=str(item.get("href", "")),
            snippet=str(item.get("body", "")),
        )
        for index, item in enumerate(raw_results, start=1)
    ]

    return SearchResponse(query=query, results=results)
