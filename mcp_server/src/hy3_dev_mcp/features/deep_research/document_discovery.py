"""Official-document discovery for deep research."""

from __future__ import annotations

import logging
import re
from typing import cast
from urllib.parse import urlparse

from openai import OpenAI

from hy3_dev_mcp.features.deep_research.research_plan import (
    ResearchPlan,
    build_research_plan,
)
from hy3_dev_mcp.features.deep_research.schemas import (
    DocumentCandidate,
    ResearchRequest,
    SourceKind,
)

LOGGER = logging.getLogger(__name__)
_URL_PATTERN = re.compile(
    r"https?://[A-Za-z0-9][A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]*",
    re.IGNORECASE,
)


class DiscoveryError(RuntimeError):
    """Raised when documentation sources cannot be located."""


class OfficialDocumentDiscovery:
    """Ask Hy3 to discover current documentation URLs."""

    def __init__(
        self,
        api_key: str | None,
        base_url: str | None,
        model: str | None,
        timeout_seconds: float = 20.0,
        client: object | None = None,
        max_search_queries: int = 3,
    ) -> None:
        self._model = model
        self._timeout_seconds = timeout_seconds
        self._max_search_queries = max(1, min(max_search_queries, 6))
        self._search_stats = {
            "queries_attempted": 0,
            "candidates_discovered": 0,
        }
        self._client = client
        if self._client is None and api_key and base_url and model:
            self._client = OpenAI(
                api_key=api_key,
                base_url=base_url,
                timeout=timeout_seconds,
                max_retries=1,
            )

    def discover(self, request: ResearchRequest) -> list[DocumentCandidate]:
        """Compatibility wrapper that returns only first-stage documentation candidates."""
        return self.discover_primary(request, build_research_plan(request))

    @property
    def search_stats(self) -> dict[str, int]:
        return dict(self._search_stats)

    def reset_search_stats(self) -> None:
        self._search_stats = {
            "queries_attempted": 0,
            "candidates_discovered": 0,
        }

    def discover_primary(
        self,
        request: ResearchRequest,
        plan: ResearchPlan,
    ) -> list[DocumentCandidate]:
        """Locate official documentation before considering supplemental material."""
        if request.official_docs_url:
            primary = DocumentCandidate(
                url=request.official_docs_url,
                source_kind=_infer_source_kind(request.official_docs_url, None),
                verification="user_confirmed_url",
            )
            return [primary]

        if not self._client or not self._model:
            raise DiscoveryError(
                "Tool1 requires Hy3 web-search capability. Configure HY3_API_KEY, "
                "HY3_BASE_URL, and HY3_MODEL. Tool1 uses HY3_MODEL for web "
                "search by default; set HY3_WEB_SEARCH_MODEL only when your "
                "TokenHub account requires another supported search model."
            )

        domain = _normalize_domain(request.official_domain)
        candidates = self._search_many(
            _discovery_queries(
                request,
                plan,
                _primary_search_suffix(plan),
                include_requested_version=True,
            ),
            domain,
            verification=(
                "user_confirmed_domain"
                if domain
                else "auto_discovered"
            ),
            max_queries=(
                2 if "release_notes" in plan.verification_targets else None
            ),
        )
        unique_candidates = _prioritize(
            _deduplicate(candidates),
            official_name_hint=plan.technology,
        )
        if not unique_candidates:
            raise DiscoveryError(
                "Automatic documentation search found no usable candidates. "
                "Retry with a more specific research question."
            )
        return unique_candidates

    def discover_supplemental(
        self,
        request: ResearchRequest,
        plan: ResearchPlan,
    ) -> list[DocumentCandidate]:
        """Locate version and announcement evidence only after documentation is insufficient."""
        domain = _normalize_domain(request.official_domain) or (
            _url_domain(request.official_docs_url)
            if request.official_docs_url
            else None
        )
        if not self._client or not self._model:
            return []
        verification = (
            "user_confirmed_domain"
            if request.official_domain
            else (
                "same_domain_as_confirmed_url"
                if domain
                else "auto_discovered"
            )
        )
        return _prioritize(
            _deduplicate(
                self._search_many(
                    _discovery_queries(
                        request,
                        plan,
                        _supplemental_search_suffix(plan),
                        include_requested_version=False,
                    ),
                    domain,
                    verification,
                    max_queries=1,
                )
            )
        )

    def discover_documentation_fallback(
        self,
        request: ResearchRequest,
        plan: ResearchPlan,
    ) -> list[DocumentCandidate]:
        """Find related official docs only after the supplied primary page is insufficient."""
        domain = _normalize_domain(request.official_domain) or (
            _url_domain(request.official_docs_url)
            if request.official_docs_url
            else None
        )
        if not self._client or not self._model:
            return []
        verification = (
            "user_confirmed_domain"
            if request.official_domain
            else (
                "same_domain_as_confirmed_url"
                if domain
                else "auto_discovered"
            )
        )
        candidates = self._search_many(
            _discovery_queries(
                request,
                plan,
                _primary_search_suffix(plan),
                include_requested_version=True,
            ),
            domain,
            verification,
            max_queries=1,
        )
        return _prioritize(
            [
                candidate
                for candidate in _deduplicate(candidates)
                if candidate.source_kind in {"official_docs", "api_reference"}
            ],
            official_name_hint=plan.technology,
        )

    def discover_follow_up(
        self,
        request: ResearchRequest,
        plan: ResearchPlan,
        uncovered_goals: tuple[str, ...],
    ) -> list[DocumentCandidate]:
        """Use one remaining search call to fill an evidence gap after analysis."""
        if not self._client or not self._model or not uncovered_goals:
            return []
        domain = _normalize_domain(request.official_domain) or (
            _url_domain(request.official_docs_url)
            if request.official_docs_url
            else None
        )
        verification = (
            "user_confirmed_domain"
            if request.official_domain
            else (
                "same_domain_as_confirmed_url"
                if domain
                else "auto_discovered"
            )
        )
        candidates = self._search_many(
            (
                f"{request.technology or plan.technology} official documentation "
                f"{' '.join(uncovered_goals)}: {request.question}",
            ),
            domain,
            verification,
            max_queries=1,
        )
        return _prioritize(
            _deduplicate(candidates),
            official_name_hint=plan.technology,
        )

    def _search(
        self,
        query: str,
        domain: str | None,
        verification: str,
    ) -> list[DocumentCandidate]:
        try:
            response = self._client.chat.completions.create(
                model=self._model,
                temperature=0,
                extra_body={
                    "web_search_options": {
                        "enable": True,
                        "search_source": "lite",
                    }
                },
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Use Hy3 TokenHub web search to find current official "
                            "documentation URLs. Do not ask the MCP client, user, "
                            "or another agent to search for you."
                        ),
                    },
                    {
                        "role": "user",
                        "content": _build_discovery_prompt(query, domain),
                    },
                ],
            )
        except Exception as error:
            raise DiscoveryError(
                "Hy3 documentation discovery failed. Check HY3 configuration, "
                "network access, and whether the selected Hy3 deployment supports "
                "web search."
            ) from error

        try:
            message = response.choices[0].message
        except AttributeError as error:
            raise DiscoveryError(
                "Hy3 documentation discovery returned an invalid structured response."
            ) from error
        results = _search_results_or_content_urls(message)
        candidates: list[DocumentCandidate] = []
        for result in results:
            item = _search_result_to_dict(result)
            if not item:
                continue
            url = str(item.get("url", "")).strip()
            if not _is_http_url(url):
                continue
            if domain and not _matches_domain(url, domain):
                continue

            title = str(
                item.get("name")
                or item.get("title")
                or item.get("site")
                or ""
            ).strip()
            raw_kind = str(item.get("source_kind", "")).strip()
            kind = _valid_source_kind(raw_kind) or _infer_source_kind(url, title)
            candidates.append(
                DocumentCandidate(
                    url=url,
                    source_kind=kind,
                    verification=verification,
                )
            )

        LOGGER.info("Hy3 located %s documentation candidates for query.", len(candidates))
        return candidates

    def _search_many(
        self,
        queries: tuple[str, ...],
        domain: str | None,
        verification: str,
        max_queries: int | None = None,
    ) -> list[DocumentCandidate]:
        """Run part of a single-call search budget and merge candidate URLs."""
        candidates: list[DocumentCandidate] = []
        remaining = self._max_search_queries - self._search_stats["queries_attempted"]
        allowed = remaining if max_queries is None else min(remaining, max_queries)
        for query in queries[: max(0, allowed)]:
            self._search_stats["queries_attempted"] += 1
            candidates.extend(self._search(query, domain, verification))
        merged = _deduplicate(candidates)
        self._search_stats["candidates_discovered"] += len(merged)
        return merged


def _search_results_or_content_urls(message: object) -> list[object]:
    results = getattr(message, "search_results", None)
    if results is None:
        model_extra = getattr(message, "model_extra", None)
        if isinstance(model_extra, dict):
            results = model_extra.get("search_results")
    if results is None and isinstance(message, dict):
        results = message.get("search_results")
    if results is None or results == []:
        urls = _urls_from_message_content(message)
        if urls:
            # A model-returned URL remains only a discovery lead. The service still
            # fetches, extracts, and cites its public document body before analysis.
            return [{"url": url} for url in urls]
        if results is None:
            raise DiscoveryError(
                "Hy3 did not return usable documentation URLs. Configure a model with "
                "web-search capability or provide an official URL or domain."
            )
        return []
    if not isinstance(results, list):
        raise DiscoveryError(
            "Hy3 documentation discovery returned invalid structured search results."
        )

    return results


def _urls_from_message_content(message: object) -> list[str]:
    content = getattr(message, "content", None)
    if content is None and isinstance(message, dict):
        content = message.get("content")
    if not isinstance(content, str):
        return []
    return list(
        dict.fromkeys(
            url.rstrip(".,;:!?") for url in _URL_PATTERN.findall(content)
        )
    )


def _search_result_to_dict(result: object) -> dict[str, object]:
    if isinstance(result, dict):
        return result
    if hasattr(result, "model_dump"):
        dumped = result.model_dump()
        return dumped if isinstance(dumped, dict) else {}

    values: dict[str, object] = {}
    for key in ("url", "name", "title", "site", "source_kind"):
        value = getattr(result, key, None)
        if value is not None:
            values[key] = value
    return values


def _build_discovery_prompt(query: str, domain: str | None) -> str:
    domain_rule = (
        f"Only return URLs from this official domain or its subdomains: {domain}."
        if domain
        else (
            "Find the most likely official documentation, API reference, release "
            "notes, changelog, or official announcement pages. Prefer official "
            "vendor/project domains over community mirrors."
        )
    )
    return f"""
Search the current web for documentation pages needed by this research request:
{query}

{domain_rule}

Rules:
1. Use Hy3's own current web-search ability. Do not use memory-only guesses.
2. Prefer official documentation and API reference pages before release notes.
3. Do not ask the user, MCP client, or another model to find URLs.
4. Do not include conclusions; the MCP server will read returned URLs as evidence.
""".strip()


def _build_query(
    request: ResearchRequest,
    suffix: str,
    include_requested_version: bool,
) -> str:
    version_part = (
        f" {request.version}"
        if include_requested_version and request.version
        else ""
    )
    subject = request.technology.strip() or request.question
    return f"{subject}{version_part} official {suffix}: {request.question}"


def _discovery_queries(
    request: ResearchRequest,
    plan: ResearchPlan,
    suffix: str,
    include_requested_version: bool,
) -> tuple[str, ...]:
    """Turn the plan into bounded, complementary search queries."""
    version_part = (
        f" {request.version}"
        if include_requested_version and request.version
        else ""
    )
    subject = request.technology.strip() or request.question
    queries = [
        f"{subject}{version_part} official {suffix}: {request.question}",
    ]
    if plan.research_queries:
        queries.extend(
            f"{query}{version_part} {suffix}"
            for query in plan.research_queries[:2]
        )
    return tuple(dict.fromkeys(query.strip() for query in queries if query.strip()))


def _primary_search_suffix(plan: ResearchPlan) -> str:
    if "version_difference" in plan.verification_targets:
        return "documentation API reference version guide"
    return "documentation API reference"


def _supplemental_search_suffix(plan: ResearchPlan) -> str:
    if plan.needs_version_comparison:
        return "current stable release notes changelog official announcement version history"
    return "current stable release notes changelog official announcement"


def _normalize_domain(domain: str | None) -> str | None:
    if not domain:
        return None
    parsed = urlparse(domain if "://" in domain else f"https://{domain}")
    return parsed.netloc.lower() or None


def _url_domain(url: str) -> str:
    return (urlparse(url).hostname or "").lower()


def _matches_domain(url: str, domain: str) -> bool:
    hostname = (urlparse(url).hostname or "").lower()
    return hostname == domain or hostname.endswith(f".{domain}")


def _is_http_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _infer_source_kind(
    url: str,
    title: str | None,
) -> SourceKind:
    value = f"{url} {title or ''}".lower()
    if "release" in value or "changelog" in value or "whats-new" in value:
        return "release_notes"
    if "announcement" in value or "announce" in value or "blog" in value:
        return "official_announcement"
    if "api" in value or "reference" in value:
        return "api_reference"
    return "official_docs"


def _valid_source_kind(value: str) -> SourceKind | None:
    allowed = {
        "official_docs",
        "release_notes",
        "api_reference",
        "official_announcement",
        "trusted_technical",
        "candidate",
    }
    if value not in allowed:
        return None
    return cast(SourceKind, value)


def _deduplicate(
    candidates: list[DocumentCandidate],
) -> list[DocumentCandidate]:
    seen: set[str] = set()
    unique: list[DocumentCandidate] = []
    for candidate in candidates:
        normalized = _canonical_candidate_url(candidate.url)
        if normalized in seen:
            continue
        seen.add(normalized)
        unique.append(candidate)
    return unique


def _canonical_candidate_url(url: str) -> str:
    """Deduplicate cosmetic URL variants without changing the fetch URL."""
    parsed = urlparse(url)
    netloc = parsed.netloc.rsplit("@", 1)[-1].lower()
    path = parsed.path.rstrip("/") or "/"
    return f"{parsed.scheme.lower()}://{netloc}{path}"


def _prioritize(
    candidates: list[DocumentCandidate],
    official_name_hint: str = "",
) -> list[DocumentCandidate]:
    source_priority = {
        "api_reference": 0,
        "official_docs": 1,
        "release_notes": 2,
        "official_announcement": 3,
        "trusted_technical": 4,
        "candidate": 5,
    }
    return sorted(
        candidates,
        key=lambda candidate: (
            _official_domain_rank(candidate, official_name_hint),
            source_priority[candidate.source_kind],
        ),
    )


def _official_domain_rank(
    candidate: DocumentCandidate,
    official_name_hint: str,
) -> int:
    """Prefer a vendor-named domain before similarly typed third-party pages."""
    if candidate.verification != "auto_discovered":
        return 0
    hostname = (urlparse(candidate.url).hostname or "").lower()
    tokens = re.findall(r"[a-z0-9]{4,}", official_name_hint.lower())
    return 0 if any(token in hostname for token in tokens) else 1
