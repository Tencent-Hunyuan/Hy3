"""Deterministic question analysis used to plan documentation research."""

from __future__ import annotations

import re
from dataclasses import dataclass

from hy3_dev_mcp.features.deep_research.schemas import ResearchRequest

_TOKEN_PATTERN = re.compile(r"[A-Za-z][A-Za-z0-9_./:-]{1,}")
_CHINESE_SEQUENCE_PATTERN = re.compile(r"[\u4e00-\u9fff]{2,}")
_COMPARISON_TERMS = (
    "difference",
    "compare",
    "comparison",
    "changed",
    "change",
    "versus",
    "vs",
    "差异",
    "区别",
    "对比",
    "变化",
    "变更",
)
_VERSION_TERMS = (
    "version",
    "release",
    "latest",
    "stable",
    "版本",
    "发布",
    "最新",
    "稳定",
)
_STOP_WORDS = {
    "about",
    "and",
    "are",
    "current",
    "does",
    "how",
    "latest",
    "official",
    "please",
    "should",
    "that",
    "the",
    "this",
    "what",
    "with",
    "api",
    "mcp",
    "openai",
}
_CHINESE_STOP_WORDS = {
    "一下",
    "什么",
    "怎么",
    "如何",
    "是否",
    "这个",
    "那个",
    "请问",
    "相关",
    "说明",
}


@dataclass(frozen=True)
class ResearchPlan:
    """The explicit, inspectable plan derived from a research request."""

    technology: str
    requested_version: str | None
    target_terms: tuple[str, ...]
    verification_targets: tuple[str, ...]
    needs_version_comparison: bool
    version_strategy: str
    research_queries: tuple[str, ...] = ()
    research_goals: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "technology": self.technology,
            "requested_version": self.requested_version,
            "target_terms": list(self.target_terms),
            "verification_targets": list(self.verification_targets),
            "needs_version_comparison": self.needs_version_comparison,
            "version_strategy": self.version_strategy,
            "research_queries": list(self.research_queries),
            "research_goals": list(self.research_goals),
        }


def build_research_plan(request: ResearchRequest) -> ResearchPlan:
    """Create a deterministic plan without inventing unstated requirements."""
    question = request.question.lower()
    technology = request.technology.strip() or _infer_technology(request.question)
    terms = _query_terms(request.question, technology, request.version)
    needs_comparison = bool(request.version) or _contains_any(
        question,
        _COMPARISON_TERMS,
    )
    needs_version_check = not request.version or needs_comparison or _contains_any(
        question,
        _VERSION_TERMS,
    )
    verification_targets = ["official_documentation"]
    if needs_version_check:
        verification_targets.append("release_notes")
    if needs_comparison:
        verification_targets.append("version_difference")

    subject = technology or request.question
    query_candidates = [
        f"{subject} official documentation {request.question}",
        f"{subject} official API reference {request.question}",
    ]
    if needs_version_check:
        query_candidates.append(
            f"{subject} official release notes changelog current version {request.question}"
        )
    queries = tuple(dict.fromkeys(query.strip() for query in query_candidates if query.strip()))
    goals = tuple(
        goal
        for goal in (
            "locate the official documentation or API reference for the requested capability",
            "locate version-specific behavior, parameters, and examples",
            "verify release, stability, and documented version differences",
        )[: len(queries)]
    )

    return ResearchPlan(
        technology=technology,
        requested_version=request.version,
        target_terms=terms,
        verification_targets=tuple(verification_targets),
        needs_version_comparison=needs_comparison,
        version_strategy=(
            "requested_version_and_current_stable"
            if request.version
            else "current_stable"
        ),
        research_queries=queries,
        research_goals=goals,
    )


def _query_terms(*values: str | None) -> tuple[str, ...]:
    terms: list[str] = []
    for value in values:
        if not value:
            continue
        for token in _TOKEN_PATTERN.findall(value.lower()):
            if token not in _STOP_WORDS and token not in terms:
                terms.append(token)
        for sequence in _CHINESE_SEQUENCE_PATTERN.findall(value):
            for index in range(len(sequence) - 1):
                term = sequence[index : index + 2]
                if term not in _CHINESE_STOP_WORDS and term not in terms:
                    terms.append(term)
    return tuple(terms)


def _infer_technology(question: str) -> str:
    product_match = re.search(
        r"(?:腾讯)?混元\s*\d+(?:\.\d+){0,3}",
        question,
        flags=re.IGNORECASE,
    )
    if product_match:
        return re.sub(r"\s+", "", product_match.group(0))

    tokens = _TOKEN_PATTERN.findall(question)
    meaningful = [
        token
        for token in tokens
        if token.lower() not in _STOP_WORDS and len(token) > 2
    ]
    if meaningful:
        return meaningful[0]
    sequences = _CHINESE_SEQUENCE_PATTERN.findall(question)
    for sequence in sequences:
        if sequence not in _CHINESE_STOP_WORDS:
            return sequence[:12]
    return "用户问题中的技术对象"


def _contains_any(text: str, terms: tuple[str, ...]) -> bool:
    return any(term in text for term in terms)
