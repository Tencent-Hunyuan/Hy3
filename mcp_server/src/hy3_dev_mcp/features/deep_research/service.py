"""Complete deep research workflow."""

from __future__ import annotations

import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Protocol, runtime_checkable

from hy3_dev_mcp.features.deep_research.document_discovery import DiscoveryError
from hy3_dev_mcp.features.deep_research.document_extractor import (
    DocumentExtractor,
    ExtractedDocument,
    select_relevant_sections,
)
from hy3_dev_mcp.features.deep_research.document_fetcher import (
    redact_document_url,
)
from hy3_dev_mcp.features.deep_research.hy3_analysis import (
    ResearchAnalyzer,
    ResearchAnalysisError,
    evidence_quote_matches,
)
from hy3_dev_mcp.features.deep_research.conflict_detection import (
    detect_source_conflicts,
    detect_version_differences,
)
from hy3_dev_mcp.features.deep_research.research_plan import (
    ResearchPlan,
    build_research_plan,
)
from hy3_dev_mcp.features.deep_research.schemas import (
    DocumentCandidate,
    DocumentPage,
    DocumentSection,
    EvidenceSource,
    ResearchReport,
    ResearchRequest,
    ResearchSynthesis,
    SourceKind,
    StableVersionEvidence,
)
from hy3_dev_mcp.features.deep_research.source_policy import user_confirmed_supplements
from hy3_dev_mcp.features.deep_research.stable_version import (
    ResolvedStableVersion,
    resolve_stable_version,
)

LOGGER = logging.getLogger(__name__)


class CandidateDiscovery(Protocol):
    def discover(self, request: ResearchRequest) -> list[DocumentCandidate]:
        """Locate documentation candidates."""


@runtime_checkable
class StagedCandidateDiscovery(CandidateDiscovery, Protocol):
    def discover_primary(
        self,
        request: ResearchRequest,
        plan: ResearchPlan,
    ) -> list[DocumentCandidate]:
        """Locate first-stage official documentation candidates."""

    def discover_supplemental(
        self,
        request: ResearchRequest,
        plan: ResearchPlan,
    ) -> list[DocumentCandidate]:
        """Locate second-stage official release or announcement candidates."""


@runtime_checkable
class DocumentationFallbackDiscovery(Protocol):
    def discover_documentation_fallback(
        self,
        request: ResearchRequest,
        plan: ResearchPlan,
    ) -> list[DocumentCandidate]:
        """Locate related official technical documentation after primary evidence fails."""


@runtime_checkable
class FollowUpCandidateDiscovery(CandidateDiscovery, Protocol):
    def discover_follow_up(
        self,
        request: ResearchRequest,
        plan: ResearchPlan,
        uncovered_goals: tuple[str, ...],
    ) -> list[DocumentCandidate]:
        """Locate one bounded set of pages for an evidence gap."""


class PageFetcher(Protocol):
    def fetch(self, url: str) -> str:
        """Fetch a documentation page."""


class DeepResearchService:
    """Orchestrate discovery, document evidence collection, and Hy3 synthesis."""

    def __init__(
        self,
        discovery: CandidateDiscovery,
        fetcher: PageFetcher,
        extractor: DocumentExtractor,
        analyzer: ResearchAnalyzer | None,
        fetch_concurrency: int = 3,
    ) -> None:
        self._discovery = discovery
        self._fetcher = fetcher
        self._extractor = extractor
        self._analyzer = analyzer
        self._fetch_concurrency = max(1, min(fetch_concurrency, 6))

    def research(
        self,
        request: ResearchRequest,
    ) -> ResearchReport:
        """Run the complete single-call research workflow."""
        started_at = time.perf_counter()
        plan = build_research_plan(request)
        research_stats: dict[str, object] = {
            "planned_queries": len(plan.research_queries),
            "planned_research_goals": len(plan.research_goals),
            "search_queries": 0,
            "candidates_discovered": 0,
            "sources_read": 0,
            "sources_used": 0,
            "fetch_concurrency": self._fetch_concurrency,
            "research_rounds": 1,
            "follow_up_attempted": False,
            "follow_up_added_sources": 0,
            "analysis_recovery_sources": 0,
        }
        reset_stats = getattr(self._discovery, "reset_search_stats", None)
        if callable(reset_stats):
            reset_stats()
        if not request.technology.strip():
            request = request.__class__(
                question=request.question,
                technology=plan.technology,
                version=request.version,
                official_docs_url=request.official_docs_url,
                official_domain=request.official_domain,
                trusted_supplement_urls=request.trusted_supplement_urls,
                max_sources=request.max_sources,
            )
        primary_candidates = self._discover_primary(request, plan)
        self._update_discovery_stats(research_stats, primary_candidates)
        if not self._analyzer:
            raise DeepResearchError(
                "Missing required Hy3 configuration: HY3_API_KEY, HY3_BASE_URL. "
                "A documentation source was found, but Hy3 analysis cannot run."
            )

        sources, warnings, uncovered_sources = self._collect_evidence(
            request,
            primary_candidates,
            source_limit=self._primary_source_limit(request, plan),
        )
        research_stats["sources_read"] = len(sources) + len(uncovered_sources)
        if (
            not _has_primary_documentation_evidence(sources)
            and len(sources) < request.max_sources
        ):
            fallback_sources, fallback_warnings, fallback_uncovered = (
                self._collect_evidence(
                request,
                self._documentation_fallback_candidates(request, plan),
                source_limit=self._fallback_documentation_limit(
                    request,
                    plan,
                    len(sources),
                ),
                existing_urls={source.url.rstrip("/") for source in sources},
                source_id_start=len(sources) + len(uncovered_sources),
                )
            )
            sources.extend(fallback_sources)
            warnings.extend(fallback_warnings)
            uncovered_sources.extend(fallback_uncovered)
            research_stats["sources_read"] = len(sources) + len(uncovered_sources)

        try:
            supplemental_candidates = self._supplemental_candidates(request, plan)
            self._update_discovery_stats(research_stats, supplemental_candidates)
        except DiscoveryError as error:
            LOGGER.warning("Unable to discover supplemental sources: %s", error)
            warnings.append(
                "Supplemental source discovery failed; primary evidence was retained."
            )
            supplemental_candidates = []
        if supplemental_candidates and len(sources) < request.max_sources:
            supplemental_sources, supplemental_warnings, supplemental_uncovered = (
                self._collect_evidence(
                request,
                supplemental_candidates,
                source_limit=self._supplemental_source_limit(request, len(sources)),
                existing_urls={source.url.rstrip("/") for source in sources},
                source_id_start=len(sources) + len(uncovered_sources),
                )
            )
            sources.extend(supplemental_sources)
            warnings.extend(supplemental_warnings)
            uncovered_sources.extend(supplemental_uncovered)
            research_stats["sources_read"] = len(sources) + len(uncovered_sources)

        if (
            not _has_primary_documentation_evidence(sources)
            and len(sources) < request.max_sources
        ):
            supplement_sources, supplement_warnings, supplement_uncovered = (
                self._collect_evidence(
                request,
                user_confirmed_supplements(request),
                source_limit=request.max_sources - len(sources),
                existing_urls={source.url.rstrip("/") for source in sources},
                source_id_start=len(sources) + len(uncovered_sources),
                )
            )
            sources.extend(supplement_sources)
            warnings.extend(supplement_warnings)
            uncovered_sources.extend(supplement_uncovered)
            research_stats["sources_read"] = len(sources) + len(uncovered_sources)

        if not sources:
            if uncovered_sources:
                return _insufficient_evidence_report(
                    request=request,
                    plan=plan,
                    sources=tuple(uncovered_sources[: request.max_sources]),
                    warnings=tuple(warnings),
                    research_stats=self._finalize_stats(
                        research_stats,
                        started_at,
                        len(sources),
                        len(uncovered_sources),
                        plan,
                        list(uncovered_sources),
                    ),
                )
            raise DeepResearchError(
                "No documentation pages could be read after automatic search. "
                "Search snippets were not used as evidence; retry later or check "
                "network access."
            )

        try:
            synthesis = self._analyzer.analyze(request, tuple(sources))
            _validate_synthesis_evidence(synthesis, tuple(sources))
        except ResearchAnalysisError as error:
            synthesis = self._recover_synthesis_per_source(request, sources)
            research_stats["analysis_recovery_sources"] = min(2, len(sources))
            if synthesis is not None:
                warnings.append(
                    "Combined evidence analysis was invalid; retained only "
                    "individually verified source findings."
                )
            else:
                return _insufficient_evidence_report(
                    request=request,
                    plan=plan,
                    sources=tuple(sources),
                    warnings=tuple(
                        (*warnings, "Hy3 analysis could not produce verified citations.")
                    ),
                    research_stats=self._finalize_stats(
                        research_stats,
                        started_at,
                        len(sources),
                        len(uncovered_sources),
                        plan,
                        sources,
                    ),
                    analysis_error=error,
                )
        if not synthesis.key_findings and len(sources) < request.max_sources:
            uncovered_goals = _uncovered_research_goals(plan, sources)
            follow_up_candidates = self._follow_up_candidates(
                request,
                plan,
                uncovered_goals,
            )
            self._update_discovery_stats(research_stats, follow_up_candidates)
            research_stats["follow_up_attempted"] = bool(uncovered_goals)
            if follow_up_candidates:
                follow_up_sources, follow_up_warnings, follow_up_uncovered = (
                    self._collect_evidence(
                        request,
                        follow_up_candidates,
                        source_limit=request.max_sources - len(sources),
                        existing_urls={source.url.rstrip("/") for source in sources},
                        source_id_start=len(sources) + len(uncovered_sources),
                    )
                )
                if follow_up_sources:
                    sources.extend(follow_up_sources)
                    warnings.extend(follow_up_warnings)
                    uncovered_sources.extend(follow_up_uncovered)
                    research_stats["research_rounds"] = 2
                    research_stats["follow_up_added_sources"] = len(follow_up_sources)
                    research_stats["sources_read"] = (
                        len(sources) + len(uncovered_sources)
                    )
                    try:
                        synthesis = self._analyzer.analyze(request, tuple(sources))
                        _validate_synthesis_evidence(synthesis, tuple(sources))
                    except ResearchAnalysisError as error:
                        return _insufficient_evidence_report(
                            request=request,
                            plan=plan,
                            sources=tuple(sources),
                            warnings=tuple(
                                (
                                    *warnings,
                                    "Hy3 analysis could not produce verified citations.",
                                )
                            ),
                            research_stats=self._finalize_stats(
                                research_stats,
                                started_at,
                                len(sources),
                                len(uncovered_sources),
                                plan,
                                sources,
                            ),
                            analysis_error=error,
                        )
        stable_version = resolve_stable_version(tuple(sources))
        stable_version_evidence = _stable_version_evidence(stable_version, sources)
        version_assumption = _version_assumption(
            request,
            stable_version_evidence,
            synthesis.version_basis,
        )
        version_uncertainties = _version_uncertainties(
            request,
            sources,
            stable_version_evidence,
        )
        source_warnings = _source_warnings(sources)
        conflicts = detect_source_conflicts(tuple(sources), plan)
        version_differences = detect_version_differences(tuple(sources))
        return ResearchReport(
            question=request.question,
            technology=request.technology,
            requested_version=request.version,
            research_plan=plan.to_dict(),
            version_assumption=version_assumption,
            stable_version_evidence=stable_version_evidence,
            summary=synthesis.summary,
            summary_evidence_quotes=synthesis.summary_evidence_quotes,
            version_basis_evidence_quotes=synthesis.version_basis_evidence_quotes,
            key_findings=synthesis.key_findings,
            sources=tuple(sources),
            uncertainties=tuple(
                dict.fromkeys(
                    (
                        *version_uncertainties,
                        *synthesis.uncertainties,
                        *(
                            f"来源冲突：{conflict.details}"
                            for conflict in conflicts
                        ),
                    )
                )
            ),
            version_differences=version_differences,
            conflicts=conflicts,
            next_steps=synthesis.next_steps,
            warnings=tuple(dict.fromkeys((*warnings, *source_warnings))),
            status=("success" if synthesis.key_findings else "insufficient_evidence"),
            research_stats=self._finalize_stats(
                research_stats,
                started_at,
                len(sources),
                len(uncovered_sources),
                plan,
                sources,
            ),
        )

    def _update_discovery_stats(
        self,
        stats: dict[str, object],
        candidates: list[DocumentCandidate],
    ) -> None:
        stats["candidates_discovered"] = int(stats["candidates_discovered"]) + len(candidates)
        discovery_stats = getattr(self._discovery, "search_stats", None)
        if isinstance(discovery_stats, dict):
            stats["search_queries"] = int(discovery_stats.get("queries_attempted", 0))

    @staticmethod
    def _finalize_stats(
        stats: dict[str, object],
        started_at: float,
        sources_used: int,
        uncovered_sources: int,
        plan: ResearchPlan | None = None,
        sources: list[EvidenceSource] | None = None,
    ) -> dict[str, object]:
        finalized = dict(stats)
        finalized["sources_used"] = sources_used
        finalized["uncovered_sources"] = uncovered_sources
        if plan is not None and sources is not None:
            finalized["goal_coverage"] = _goal_coverage(plan, sources)
        finalized["duration_ms"] = round((time.perf_counter() - started_at) * 1000)
        return finalized

    def _discover_primary(
        self,
        request: ResearchRequest,
        plan: ResearchPlan,
    ) -> list[DocumentCandidate]:
        discovery = self._discovery
        if isinstance(discovery, StagedCandidateDiscovery):
            return discovery.discover_primary(request, plan)
        return discovery.discover(request)

    def _documentation_fallback_candidates(
        self,
        request: ResearchRequest,
        plan: ResearchPlan,
    ) -> list[DocumentCandidate]:
        discovery = self._discovery
        if isinstance(discovery, DocumentationFallbackDiscovery):
            return _deduplicate_candidates(
                discovery.discover_documentation_fallback(request, plan)
            )
        return []

    def _supplemental_candidates(
        self,
        request: ResearchRequest,
        plan: ResearchPlan,
    ) -> list[DocumentCandidate]:
        if "release_notes" not in plan.verification_targets:
            return []
        discovery = self._discovery
        if isinstance(discovery, StagedCandidateDiscovery):
            return _deduplicate_candidates(
                discovery.discover_supplemental(request, plan)
            )
        return []

    def _follow_up_candidates(
        self,
        request: ResearchRequest,
        plan: ResearchPlan,
        uncovered_goals: tuple[str, ...],
    ) -> list[DocumentCandidate]:
        discovery = self._discovery
        if isinstance(discovery, FollowUpCandidateDiscovery):
            try:
                return _deduplicate_candidates(
                    discovery.discover_follow_up(request, plan, uncovered_goals)
                )
            except DiscoveryError as error:
                LOGGER.warning("Unable to discover evidence-gap follow-up: %s", error)
        return []

    def _recover_synthesis_per_source(
        self,
        request: ResearchRequest,
        sources: list[EvidenceSource],
    ) -> ResearchSynthesis | None:
        """Keep verified partial findings when a combined model response is invalid."""
        if not self._analyzer:
            return None
        verified: list[ResearchSynthesis] = []
        for source in sources[:2]:
            try:
                synthesis = self._analyzer.analyze(request, (source,))
                _validate_synthesis_evidence(synthesis, (source,))
            except (DeepResearchError, ResearchAnalysisError):
                continue
            if synthesis.key_findings:
                verified.append(synthesis)
        if not verified:
            return None

        first = verified[0]
        findings = tuple(
            dict.fromkeys(
                finding
                for synthesis in verified
                for finding in synthesis.key_findings
            )
        )
        return ResearchSynthesis(
            summary=first.summary,
            version_basis=first.version_basis,
            key_findings=findings,
            uncertainties=tuple(
                dict.fromkeys(
                    item
                    for synthesis in verified
                    for item in synthesis.uncertainties
                )
            ),
            next_steps=tuple(
                dict.fromkeys(
                    item
                    for synthesis in verified
                    for item in synthesis.next_steps
                )
            ),
            summary_evidence_quotes=first.summary_evidence_quotes,
            version_basis_evidence_quotes=first.version_basis_evidence_quotes,
        )

    def _primary_source_limit(
        self,
        request: ResearchRequest,
        plan: ResearchPlan,
    ) -> int:
        """Reserve slots for release evidence and one evidence-gap retry."""
        if (
            "release_notes" in plan.verification_targets
            and request.max_sources > 2
            and isinstance(self._discovery, StagedCandidateDiscovery)
        ):
            return request.max_sources - 2
        if (
            "release_notes" in plan.verification_targets
            and request.max_sources > 1
            and isinstance(self._discovery, StagedCandidateDiscovery)
        ):
            return request.max_sources - 1
        return request.max_sources

    def _fallback_documentation_limit(
        self,
        request: ResearchRequest,
        plan: ResearchPlan,
        current_source_count: int,
    ) -> int:
        remaining = request.max_sources - current_source_count
        if (
            "release_notes" in plan.verification_targets
            and request.max_sources > 2
            and isinstance(self._discovery, StagedCandidateDiscovery)
        ):
            return max(1, remaining - 2)
        if (
            "release_notes" in plan.verification_targets
            and remaining > 1
            and isinstance(self._discovery, StagedCandidateDiscovery)
        ):
            return remaining - 1
        return remaining

    @staticmethod
    def _supplemental_source_limit(
        request: ResearchRequest,
        current_source_count: int,
    ) -> int:
        remaining = request.max_sources - current_source_count
        if request.max_sources > 2 and remaining > 1:
            return remaining - 1
        return remaining

    def _collect_evidence(
        self,
        request: ResearchRequest,
        candidates: list[DocumentCandidate],
        source_limit: int,
        existing_urls: set[str] | None = None,
        source_id_start: int = 0,
    ) -> tuple[list[EvidenceSource], list[str], list[EvidenceSource]]:
        sources: list[EvidenceSource] = []
        warnings: list[str] = []
        uncovered_sources: list[EvidenceSource] = []
        query = " ".join(
            value for value in (request.question, request.technology, request.version) if value
        )
        seen_urls = set() if existing_urls is None else set(existing_urls)

        candidates_to_process: list[DocumentCandidate] = []
        for candidate in candidates:
            normalized_url = redact_document_url(candidate.url).rstrip("/")
            if normalized_url in seen_urls:
                continue
            candidates_to_process.append(candidate)
        candidates_to_process = candidates_to_process[: max(source_limit * 2, source_limit)]

        def collect(
            candidate: DocumentCandidate,
        ) -> tuple[
            DocumentCandidate,
            ExtractedDocument | None,
            tuple[DocumentSection, ...],
            str | None,
        ]:
            try:
                html = self._fetcher.fetch(candidate.url)
                source_url = redact_document_url(candidate.url)
                extracted = self._extractor.extract(
                    html=html,
                    url=source_url,
                    verification=candidate.verification,
                    source_kind=candidate.source_kind,
                )
                sections = _select_evidence_sections(
                    page=extracted.page,
                    query=query,
                    source_kind=candidate.source_kind,
                )
                return candidate, extracted, sections, None
            except Exception as error:
                return candidate, None, (), str(error)

        workers = min(self._fetch_concurrency, len(candidates_to_process))
        if workers:
            with ThreadPoolExecutor(max_workers=workers) as executor:
                collected = list(executor.map(collect, candidates_to_process))
        else:
            collected = []
        for candidate, extracted, sections, error in collected:
            if len(sources) >= source_limit:
                break
            if error or extracted is None:
                LOGGER.warning(
                    "Unable to use documentation candidate %s: %s",
                    redact_document_url(candidate.url),
                    error or "unknown extraction failure",
                )
                warnings.append(
                    f"Could not read source: {redact_document_url(candidate.url)}"
                )
                continue

            if not sections:
                warnings.append(
                    f"No relevant readable content found: {redact_document_url(candidate.url)}"
                )
                uncovered_sources.append(
                    EvidenceSource(
                        source_id=(
                            f"source-{source_id_start + len(sources) + len(uncovered_sources) + 1}"
                        ),
                        title=extracted.page.title,
                        url=extracted.page.url,
                        retrieved_at=datetime.now(timezone.utc).isoformat(),
                        version=extracted.page.version,
                        updated_at=extracted.page.updated_at,
                        verification=extracted.page.verification,
                        source_kind=extracted.page.source_kind,
                        sections=(),
                    )
                )
                continue

            seen_urls.add(normalized_url)
            sources.append(
                EvidenceSource(
                    source_id=f"source-{source_id_start + len(sources) + 1}",
                    title=extracted.page.title,
                    url=extracted.page.url,
                    retrieved_at=datetime.now(timezone.utc).isoformat(),
                    version=extracted.page.version,
                    updated_at=extracted.page.updated_at,
                    verification=extracted.page.verification,
                    source_kind=extracted.page.source_kind,
                    sections=sections,
                )
            )

        return sources, warnings, uncovered_sources


class DeepResearchError(RuntimeError):
    """Raised when the complete deep research workflow cannot finish safely."""


def _insufficient_evidence_report(
    request: ResearchRequest,
    plan: ResearchPlan,
    sources: tuple[EvidenceSource, ...],
    warnings: tuple[str, ...],
    research_stats: dict[str, object] | None = None,
    analysis_error: Exception | None = None,
) -> ResearchReport:
    """Return a completed report when readable documents do not answer the question."""
    return ResearchReport(
        question=request.question,
        technology=request.technology,
        requested_version=request.version,
        research_plan=plan.to_dict(),
        version_assumption=(
            f"用户请求版本：{request.version}。" if request.version else
            "用户未指定版本；由于没有发现相关正文，当前稳定版本无法确认。"
        ),
        stable_version_evidence=None,
        summary="已读取可用文档，但未找到能够直接回答该问题的支持性证据。",
        summary_evidence_quotes=(),
        version_basis_evidence_quotes=(),
        key_findings=(),
        sources=sources,
        uncertainties=tuple(
            dict.fromkeys(
                (
                    "已读取的文档正文未覆盖该研究问题；为避免补全猜测，未生成结论。"
                    if analysis_error is None
                    else "已读取文档，但 Hy3 未能生成可逐字验证的引文结论；"
                    "为避免未经证据支持的回答，未生成结论。",
                )
            )
        ),
        version_differences=(),
        conflicts=(),
        next_steps=("提供更具体的功能名称、版本或官方文档入口后重试。",),
        warnings=tuple(dict.fromkeys((*warnings, *_source_warnings(list(sources))))),
        status="insufficient_evidence",
        research_stats=dict(research_stats or {}),
    )


def _goal_coverage(
    plan: ResearchPlan,
    sources: list[EvidenceSource],
) -> list[dict[str, object]]:
    """Expose which planned research branches have readable evidence."""
    kinds = {source.source_kind for source in sources if source.sections}
    has_documentation = bool(kinds & {"official_docs", "api_reference"})
    has_version_material = bool(
        kinds & {"release_notes", "official_announcement"}
    ) or any(source.version for source in sources if source.sections)
    coverage: list[dict[str, object]] = []
    for goal in plan.research_goals:
        normalized = goal.lower()
        covered = (
            has_documentation
            if "documentation or api reference" in normalized
            else has_version_material
        )
        coverage.append({"goal": goal, "covered": covered})
    return coverage


def _uncovered_research_goals(
    plan: ResearchPlan,
    sources: list[EvidenceSource],
) -> tuple[str, ...]:
    return tuple(
        str(item["goal"])
        for item in _goal_coverage(plan, sources)
        if not item["covered"]
    )


def _version_assumption(
    request: ResearchRequest,
    stable_version: StableVersionEvidence | None,
    analyzer_basis: str,
) -> str:
    if request.version:
        current_version = (
            f"已从可信发布说明确认当前稳定版本为 {stable_version.version}。"
            if stable_version
            else "当前稳定版本未被可信发布说明独立确认。"
        )
        return f"用户请求版本：{request.version}。{current_version}{analyzer_basis}"

    if stable_version:
        return (
            f"用户未指定版本；本次按当前稳定版本 {stable_version.version} 研究。"
            f"{stable_version.confirmation}{analyzer_basis}"
        )
    return (
        "用户未指定版本；当前稳定版本未被可信发布说明独立确认，"
        f"因此不能将普通文档中的版本文本视为稳定版本。{analyzer_basis}"
    )


def _version_uncertainties(
    request: ResearchRequest,
    sources: list[EvidenceSource],
    stable_version: StableVersionEvidence | None,
) -> tuple[str, ...]:
    if not request.version:
        if stable_version:
            return ()
        return (
            "未提供指定版本，且可信发布说明没有明确声明当前稳定版本；"
            "普通文档中的版本标记不能替代稳定版本证据。",
        )

    detected_versions = {source.version for source in sources if source.version}
    if not detected_versions:
        return (
            f"用户指定版本为 {request.version}，但已读取页面未明确标示版本；"
            "不能确认文档是否与请求版本完全一致。",
        )
    unexpected_versions = detected_versions - {request.version}
    if unexpected_versions:
        return (
            f"用户指定版本为 {request.version}，但部分已读取页面标示的版本为 "
            f"{', '.join(sorted(unexpected_versions))}；这些页面不能视为该指定版本的完整依据。",
        )
    return ()


def _stable_version_evidence(
    resolved: ResolvedStableVersion | None,
    sources: list[EvidenceSource],
) -> StableVersionEvidence | None:
    if not resolved:
        return None

    source = next(
        source for source in sources if source.source_id == resolved.source_id
    )
    return StableVersionEvidence(
        version=resolved.version,
        source_id=source.source_id,
        title=source.title,
        url=source.url,
        updated_at=source.updated_at,
        verification=source.verification,
        confirmation=resolved.confirmation,
    )


def _select_evidence_sections(
    page: DocumentPage,
    query: str,
    source_kind: SourceKind,
) -> tuple[DocumentSection, ...]:
    relevant = select_relevant_sections(page, query)
    if source_kind not in {"release_notes", "official_announcement"}:
        return relevant

    version_sections = select_relevant_sections(
        page,
        "current latest stable release version 当前稳定版本",
        max_sections=2,
        max_characters=8_000,
    )
    selected = list(relevant)
    selected_keys = {(section.heading, section.anchor, section.text) for section in selected}
    for section in version_sections:
        key = (section.heading, section.anchor, section.text)
        if key not in selected_keys:
            selected.append(section)
            selected_keys.add(key)
    return tuple(selected)


def _source_warnings(sources: list[EvidenceSource]) -> tuple[str, ...]:
    warnings: list[str] = []
    if any(source.verification == "user_confirmed_url" for source in sources):
        warnings.append(
            "部分来源由用户确认 URL 为官方入口；系统仅在该确认范围内使用这些来源。"
        )
    if any(source.verification == "user_confirmed_domain" for source in sources):
        warnings.append(
            "部分来源被限制在用户确认的官方域名内；该域名的官方归属由用户确认。"
        )
    if any(source.verification == "user_confirmed_supplement" for source in sources):
        warnings.append(
            "部分补充来源由用户单独确认可信；这些来源仅在官方文档不足时使用。"
        )
    if any(source.verification == "auto_discovered" for source in sources):
        warnings.append(
            "部分来源由自动搜索发现；系统已读取其网页正文并保留来源标记，"
            "但官方归属仍应由用户结合返回链接复核。"
        )
    if any(
        source.verification == "same_domain_as_confirmed_url"
        for source in sources
    ):
        warnings.append(
            "部分来源与用户确认 URL 使用相同 hostname；系统据此扩展检索范围，"
            "但该域名范围并非用户单独确认。"
        )
    return tuple(warnings)


def _deduplicate_candidates(
    candidates: list[DocumentCandidate],
) -> list[DocumentCandidate]:
    seen: set[str] = set()
    unique: list[DocumentCandidate] = []
    for candidate in candidates:
        normalized = redact_document_url(candidate.url).rstrip("/")
        if normalized in seen:
            continue
        seen.add(normalized)
        unique.append(candidate)
    return unique


def _has_primary_documentation_evidence(
    sources: list[EvidenceSource],
) -> bool:
    return any(
        source.source_kind in {"official_docs", "api_reference"}
        for source in sources
    )


def _validate_synthesis_evidence(
    synthesis: "ResearchSynthesis",
    sources: tuple[EvidenceSource, ...],
) -> None:
    source_sections = {
        source.source_id: source.sections
        for source in sources
    }
    source_metadata = tuple(
        json.dumps(source.to_prompt_payload(), ensure_ascii=False)
        for source in sources
    )

    if not _quotes_exist_in_sources(
        synthesis.summary_evidence_quotes,
        source_sections,
        source_metadata,
    ):
        raise DeepResearchError(
            "Hy3 analysis returned a summary without verified document evidence."
        )
    if not _quotes_exist_in_sources(
        synthesis.version_basis_evidence_quotes,
        source_sections,
        source_metadata,
    ):
        raise DeepResearchError(
            "Hy3 analysis returned a version basis without verified document evidence."
        )

    for finding in synthesis.key_findings:
        if not finding.source_ids or any(
            source_id not in source_sections for source_id in finding.source_ids
        ):
            raise DeepResearchError(
                "Hy3 analysis returned a finding with an unknown evidence source."
            )
        if not finding.evidence_quotes or not all(
            any(
                evidence_quote_matches(quote, section.text)
                for source_id in finding.source_ids
                for section in source_sections[source_id]
            )
            for quote in finding.evidence_quotes
        ):
            raise DeepResearchError(
                "Hy3 analysis returned a finding without verified document evidence."
            )
        if any(
            not any(
                anchor == section.anchor
                for source_id in finding.source_ids
                for section in source_sections[source_id]
            )
            for anchor in finding.section_anchors
        ):
            raise DeepResearchError(
                "Hy3 analysis returned a finding with an unknown section anchor."
            )


def _quotes_exist_in_sources(
    quotes: tuple[str, ...],
    source_sections: dict[str, tuple[DocumentSection, ...]],
    source_metadata: tuple[str, ...] = (),
) -> bool:
    return bool(quotes) and all(
        any(
            evidence_quote_matches(quote, section.text)
            for sections in source_sections.values()
            for section in sections
        )
        or any(evidence_quote_matches(quote, metadata) for metadata in source_metadata)
        for quote in quotes
    )
