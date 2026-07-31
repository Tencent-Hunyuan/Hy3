"""MCP handler for the complete deep research tool."""

from __future__ import annotations

import re
from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from hy3_dev_mcp.config import Settings
from hy3_dev_mcp.features.deep_research.document_discovery import (
    OfficialDocumentDiscovery,
)
from hy3_dev_mcp.features.deep_research.document_extractor import (
    DocumentExtractor,
)
from hy3_dev_mcp.features.deep_research.document_fetcher import (
    DocumentFetcher,
    redact_document_url,
)
from hy3_dev_mcp.features.deep_research.hy3_analysis import (
    Hy3ResearchAnalyzer,
)
from hy3_dev_mcp.features.deep_research.schemas import ResearchRequest
from hy3_dev_mcp.features.deep_research.service import DeepResearchService

_URL_PATTERN = re.compile(
    r"https?://[A-Za-z0-9][A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]*",
    re.IGNORECASE,
)
_BARE_DOMAIN_PATTERN = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,63}(?![A-Za-z0-9_.-])"
)
_COMMON_PUBLIC_SUFFIXES = {
    "ai",
    "app",
    "cn",
    "co",
    "com",
    "cloud",
    "dev",
    "edu",
    "gov",
    "info",
    "io",
    "net",
    "org",
    "site",
    "tech",
}
_CONFIRMED_DOMAIN_PATTERN = re.compile(
    r"(?:官方域名|official domain)[:：\s]+([A-Za-z0-9.-]+\.[A-Za-z]{2,})",
    re.IGNORECASE,
)
_EXPLICIT_VERSION_PATTERN = re.compile(
    r"(?:版本|version|release|v)\s*[:：]?\s*(v?\d+(?:\.\d+){1,3})",
    re.IGNORECASE,
)
_SEMVER_PATTERN = re.compile(r"(?<![A-Za-z0-9.])v?(\d+\.\d+(?:\.\d+){0,2})(?![A-Za-z0-9.])")
_GENERIC_RESEARCH_CALL_PATTERN = re.compile(
    r"^\s*(?:请|帮我|现在|直接)?\s*"
    r"(?:调用|使用|运行|执行|call|use|run|invoke)?\s*"
    r"(?:mcp\s*的?\s*)?"
    r"(?:tool\s*1|工具\s*[一1]|deep[\s_-]*research|深度研究助手)"
    r"\s*(?:吧|一下|即可|就行)?\s*[。.!！?？]*\s*$",
    re.IGNORECASE,
)


def register_deep_research(server: FastMCP) -> None:
    """Register the complete official-document research workflow."""

    @server.tool(
        name="deep_research",
        title="深度研究助手",
        description="自动查找最新官方文档，拉取正文证据，并用 Hy3 生成研究结论。",
    )
    def deep_research(
        question: Annotated[
            str,
            Field(
                description=(
                    "用户的自然语言研究问题。Agent 必须从对话中自动提取完整问题；"
                    "用户不需要手写 JSON。若用户在对话中确认了官方 URL，也应包含在这里。"
                )
            ),
        ],
    ) -> dict[str, Any]:
        """Answer one research question from fetched documentation evidence."""
        if _is_generic_research_call(question):
            return {
                "status": "clarification_required",
                "message": (
                    "请告诉我想研究的具体技术、产品或问题；"
                    "只说调用 Tool1 还没有可执行的研究内容。"
                ),
                "required_input": "research_question",
            }
        settings = Settings.from_environment(require_hy3=True)
        request = _request_from_question(question)
        analyzer = (
            Hy3ResearchAnalyzer(
                api_key=settings.hy3_api_key,
                base_url=settings.hy3_base_url,
                model=settings.hy3_model,
                timeout_seconds=settings.hy3_timeout_seconds,
            )
            if settings.hy3_api_key and settings.hy3_base_url
            else None
        )
        service = DeepResearchService(
            discovery=OfficialDocumentDiscovery(
                api_key=settings.hy3_api_key,
                base_url=settings.hy3_base_url,
                model=settings.hy3_web_search_model,
                timeout_seconds=settings.document_fetch_timeout_seconds,
                max_search_queries=settings.research_search_query_limit,
            ),
            fetcher=DocumentFetcher(
                timeout_seconds=settings.document_fetch_timeout_seconds,
            ),
            extractor=DocumentExtractor(),
            analyzer=analyzer,
            fetch_concurrency=settings.research_fetch_concurrency,
        )
        return service.research(request).to_dict()


def _is_generic_research_call(question: str) -> bool:
    return not question.strip() or bool(
        _GENERIC_RESEARCH_CALL_PATTERN.fullmatch(question)
    )


def _request_from_question(question: str) -> ResearchRequest:
    raw_urls = tuple(url.rstrip(".,;:!?") for url in _URL_PATTERN.findall(question))
    urls = tuple(redact_document_url(url) for url in raw_urls)
    domain_match = _CONFIRMED_DOMAIN_PATTERN.search(question)
    bare_domain_match = next(
        (
            match
            for match in _BARE_DOMAIN_PATTERN.finditer(question)
            if _is_common_public_domain(match.group(0))
        ),
        None,
    ) if not domain_match and not raw_urls else None
    version = _extract_version(question)
    return ResearchRequest(
        question=_redact_question_urls(question, raw_urls, urls),
        version=version,
        official_docs_url=raw_urls[0] if raw_urls else None,
        official_domain=(
            domain_match.group(1)
            if domain_match
            else (bare_domain_match.group(0) if bare_domain_match else None)
        ),
        trusted_supplement_urls=raw_urls[1:4],
    )


def _extract_version(question: str) -> str | None:
    explicit = _EXPLICIT_VERSION_PATTERN.search(question)
    if explicit:
        return explicit.group(1).removeprefix("v")
    semantic = _SEMVER_PATTERN.search(question)
    return semantic.group(1) if semantic else None


def _is_common_public_domain(value: str) -> bool:
    return value.rsplit(".", 1)[-1].lower() in _COMMON_PUBLIC_SUFFIXES


def _redact_question_urls(
    question: str,
    raw_urls: tuple[str, ...],
    redacted_urls: tuple[str, ...],
) -> str:
    sanitized = question
    for raw_url, redacted_url in zip(raw_urls, redacted_urls, strict=True):
        sanitized = sanitized.replace(raw_url, redacted_url)
    return sanitized
