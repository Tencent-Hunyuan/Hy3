"""Script-aware lexical retrieval over the local SQLite library."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .storage import LibraryStore, SourceRecord

_CJK_SEQUENCE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]+")
_WORD = re.compile(r"[^\W_]+", flags=re.UNICODE)


class RetrievalError(ValueError):
    """A query cannot be safely or usefully searched."""


@dataclass(frozen=True, slots=True)
class SearchResult:
    source: SourceRecord
    score: float
    routes: tuple[str, ...]

    def to_dict(self, *, excerpt_chars: int = 1_200) -> dict[str, object]:
        text = self.source.text
        excerpt = text if len(text) <= excerpt_chars else text[:excerpt_chars].rstrip() + "…"
        return {
            **self.source.to_dict(include_text=False),
            "excerpt": excerpt,
            "score": round(self.score, 6),
            "routes": list(self.routes),
        }


def _quote(term: str) -> str:
    return '"' + term.replace('"', '""') + '"'


def _query_routes(query: str) -> list[tuple[str, str]]:
    routes: list[tuple[str, str]] = []
    cjk_sequences = _CJK_SEQUENCE.findall(query)

    short = [sequence for sequence in cjk_sequences if len(sequence) == 2]
    long = [sequence for sequence in cjk_sequences if len(sequence) >= 3]
    if long:
        trigram_terms = list(dict.fromkeys(long[:4]))
        all_windows = list(
            dict.fromkeys(
                sequence[index : index + 3]
                for sequence in long
                for index in range(len(sequence) - 2)
            )
        )
        remaining = 24 - len(trigram_terms)
        if len(all_windows) <= remaining:
            sampled_windows = all_windows
        elif remaining == 1:
            sampled_windows = [all_windows[-1]]
        else:
            sampled_windows = [
                all_windows[round(index * (len(all_windows) - 1) / (remaining - 1))]
                for index in range(remaining)
            ]
        trigram_terms.extend(value for value in sampled_windows if value not in trigram_terms)
        routes.append(("cjk", " OR ".join(_quote(value) for value in trigram_terms)))
    if short:
        routes.append(("bigram", " OR ".join(_quote(value) for value in short)))

    latin_tokens = [
        token
        for non_cjk_segment in _CJK_SEQUENCE.split(query)
        for token in _WORD.findall(non_cjk_segment)
        if len(token) >= 2
    ]
    if latin_tokens:
        routes.append(("latin", " OR ".join(_quote(value) for value in latin_tokens[:12])))
    return routes


class Retriever:
    def __init__(self, store: LibraryStore) -> None:
        self.store = store

    def search(
        self,
        query: str,
        *,
        course: str | None = None,
        tags: list[str] | tuple[str, ...] | None = None,
        limit: int = 8,
    ) -> list[SearchResult]:
        cleaned = " ".join(query.split())
        if not cleaned:
            raise RetrievalError("query cannot be empty")
        if len(cleaned) > 1_000:
            raise RetrievalError("query cannot exceed 1000 characters")
        if not 1 <= limit <= 20:
            raise RetrievalError("limit must be between 1 and 20")

        routes = _query_routes(cleaned)
        if not routes:
            raise RetrievalError("query is too short; use at least two Latin or two CJK characters")

        fused: dict[str, dict[str, object]] = {}
        per_route_limit = min(100, max(limit * 4, 20))
        for route, match_query in routes:
            rows = self.store.search_index(
                route,  # type: ignore[arg-type]
                match_query,
                course=course,
                tags=tags,
                limit=per_route_limit,
            )
            for rank, (source, _) in enumerate(rows, start=1):
                state = fused.setdefault(
                    source.source_id,
                    {"source": source, "score": 0.0, "routes": []},
                )
                state["score"] = float(state["score"]) + 1.0 / (60 + rank)
                route_list = state["routes"]
                assert isinstance(route_list, list)
                if route not in route_list:
                    route_list.append(route)

        query_casefold = cleaned.casefold()
        results: list[SearchResult] = []
        for state in fused.values():
            source = state["source"]
            assert isinstance(source, SourceRecord)
            score = float(state["score"])
            if query_casefold in source.text.casefold():
                score += 0.05
            results.append(
                SearchResult(
                    source=source,
                    score=score,
                    routes=tuple(str(item) for item in state["routes"]),
                )
            )
        results.sort(
            key=lambda item: (
                -item.score,
                item.source.document_title.casefold(),
                item.source.ordinal,
                item.source.source_id,
            )
        )
        selected: list[SearchResult] = []
        for candidate in results:
            if any(
                candidate.source.document_id == chosen.source.document_id
                and abs(candidate.source.ordinal - chosen.source.ordinal) <= 1
                for chosen in selected
            ):
                continue
            selected.append(candidate)
            if len(selected) >= limit:
                break
        return selected
