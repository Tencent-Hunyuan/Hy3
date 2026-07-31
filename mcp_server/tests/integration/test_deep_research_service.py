from hy3_dev_mcp.features.deep_research.document_extractor import (
    DocumentExtractor,
)
from hy3_dev_mcp.features.deep_research.document_discovery import DiscoveryError
from hy3_dev_mcp.features.deep_research.hy3_analysis import ResearchAnalysisError
from hy3_dev_mcp.features.deep_research.schemas import (
    DocumentCandidate,
    EvidenceSource,
    ResearchFinding,
    ResearchRequest,
    ResearchSynthesis,
)
from hy3_dev_mcp.features.deep_research.service import DeepResearchService


class FakeDiscovery:
    def discover(self, request: ResearchRequest) -> list[DocumentCandidate]:
        return [
            DocumentCandidate(
                url="https://docs.acme.example/sdk/2.4",
                source_kind="candidate",
                verification="user_confirmed_domain",
            )
        ]


class FakeFetcher:
    def fetch(self, url: str) -> str:
        return """
        <html><title>Acme SDK v2.4.0</title><body>
        <h1 id="configuration">Configuration</h1>
        <p>Version 2.4.0 supports configure_client(timeout=30).</p>
        </body></html>
        """


class MismatchedVersionFetcher:
    def fetch(self, url: str) -> str:
        return """
        <html><title>Acme SDK v3.0.0</title><body>
        <h1 id="configuration">Configuration</h1>
        <p>Version 3.0.0 supports configure_client(timeout=30).</p>
        </body></html>
        """


class FakeAnalyzer:
    def analyze(
        self,
        request: ResearchRequest,
        sources: tuple[EvidenceSource, ...],
    ) -> ResearchSynthesis:
        first_source = sources[0]
        first_section = first_source.sections[0]
        version_quote = next(
            (
                section.text
                for source in sources
                for section in source.sections
                if "stable release" in section.text.lower()
            ),
            first_section.text,
        )
        return ResearchSynthesis(
            summary="文档提供了所请求功能的证据。",
            version_basis="以上结论基于已抓取的文档正文。",
            key_findings=(
                ResearchFinding(
                    claim="configure_client 支持 timeout 参数。",
                    classification="fact",
                    source_ids=(first_source.source_id,),
                    section_anchors=(
                        (first_section.anchor,) if first_section.anchor else ()
                    ),
                    evidence_quotes=(first_section.text,),
                ),
            ),
            uncertainties=(),
            next_steps=("在项目中使用 timeout=30 进行验证。",),
            summary_evidence_quotes=(first_section.text,),
            version_basis_evidence_quotes=(version_quote,),
        )


def test_service_preserves_requested_version_and_returns_source_evidence() -> None:
    service = DeepResearchService(
        discovery=FakeDiscovery(),
        fetcher=FakeFetcher(),
        extractor=DocumentExtractor(),
        analyzer=FakeAnalyzer(),
    )

    report = service.research(
        ResearchRequest(
            question="如何配置 timeout？",
            technology="Acme SDK",
            version="2.4.0",
            official_domain="docs.acme.example",
        )
    )

    result = report.to_dict()

    assert result["requested_version"] == "2.4.0"
    assert "用户请求版本：2.4.0" in result["version_assumption"]
    assert result["sources"][0]["url"] == "https://docs.acme.example/sdk/2.4"
    assert result["sources"][0]["source_kind"] == "candidate"
    assert result["sources"][0]["retrieved_at"]
    assert result["key_findings"][0]["sources"][0]["source_id"] == "source-1"


def test_service_uses_auto_discovered_official_candidates_without_manual_url() -> None:
    class AutoDiscovery(FakeDiscovery):
        def discover(self, request: ResearchRequest) -> list[DocumentCandidate]:
            return [
                DocumentCandidate(
                    url="https://search-result.example/acme-sdk",
                    source_kind="candidate",
                    verification="auto_discovered",
                )
            ]

    service = DeepResearchService(
        discovery=AutoDiscovery(),
        fetcher=FakeFetcher(),
        extractor=DocumentExtractor(),
        analyzer=FakeAnalyzer(),
    )

    report = service.research(
        ResearchRequest(
            question="如何配置 timeout？",
            technology="Acme SDK",
        )
    )

    result = report.to_dict()
    assert result["status"] == "success"
    assert result["sources"][0]["verification"] == "auto_discovered"
    assert result["research_plan"]["technology"] == "Acme SDK"
    assert result["key_findings"]


def test_service_requires_hy3_configuration_only_after_source_confirmation() -> None:
    service = DeepResearchService(
        discovery=FakeDiscovery(),
        fetcher=FakeFetcher(),
        extractor=DocumentExtractor(),
        analyzer=None,
    )

    try:
        service.research(
            ResearchRequest(
                question="如何配置 timeout？",
                technology="Acme SDK",
                official_domain="docs.acme.example",
            )
        )
    except Exception as error:
        assert "Missing required Hy3 configuration" in str(error)
    else:
        raise AssertionError("Trusted research must require Hy3 configuration.")


def test_service_marks_version_mismatch_as_an_uncertainty() -> None:
    service = DeepResearchService(
        discovery=FakeDiscovery(),
        fetcher=MismatchedVersionFetcher(),
        extractor=DocumentExtractor(),
        analyzer=FakeAnalyzer(),
    )

    report = service.research(
        ResearchRequest(
            question="如何配置 timeout？",
            technology="Acme SDK",
            version="2.4.0",
            official_domain="docs.acme.example",
        )
    )

    assert any("用户指定版本为 2.4.0" in item for item in report.uncertainties)
    assert any("3.0.0" in item for item in report.uncertainties)


def test_service_uses_explicit_stable_version_from_trusted_release_notes() -> None:
    class ReleaseDiscovery(FakeDiscovery):
        def discover(self, request: ResearchRequest) -> list[DocumentCandidate]:
            return [
                DocumentCandidate(
                    url="https://docs.acme.example/releases",
                    source_kind="release_notes",
                    verification="user_confirmed_domain",
                ),
                DocumentCandidate(
                    url="https://docs.acme.example/sdk",
                    source_kind="official_docs",
                    verification="user_confirmed_domain",
                ),
            ]

    class ReleaseFetcher:
        def fetch(self, url: str) -> str:
            if url.endswith("/releases"):
                return """
                <html><title>Acme SDK Releases</title><body>
                <h1 id="latest">Latest release</h1>
                <p>The current stable release is v3.2.1.</p>
                </body></html>
                """
            return """
            <html><title>Acme SDK v3.2.1</title><body>
            <h1 id="configuration">Configuration</h1>
            <p>Version 3.2.1 supports configure_client(timeout=30).</p>
            </body></html>
            """

    service = DeepResearchService(
        discovery=ReleaseDiscovery(),
        fetcher=ReleaseFetcher(),
        extractor=DocumentExtractor(),
        analyzer=FakeAnalyzer(),
    )

    report = service.research(
        ResearchRequest(
            question="如何配置 timeout？",
            technology="Acme SDK",
            official_domain="docs.acme.example",
        )
    )

    result = report.to_dict()
    assert "按当前稳定版本 3.2.1 研究" in result["version_assumption"]
    assert result["stable_version_evidence"]["version"] == "3.2.1"
    assert result["stable_version_evidence"]["source_id"] == "source-1"


def test_service_does_not_treat_ordinary_page_version_as_stable_version() -> None:
    service = DeepResearchService(
        discovery=FakeDiscovery(),
        fetcher=FakeFetcher(),
        extractor=DocumentExtractor(),
        analyzer=FakeAnalyzer(),
    )

    report = service.research(
        ResearchRequest(
            question="如何配置 timeout？",
            technology="Acme SDK",
            official_domain="docs.acme.example",
        )
    )

    assert report.stable_version_evidence is None
    assert "当前稳定版本未被可信发布说明独立确认" in report.version_assumption


def test_service_does_not_send_irrelevant_document_content_to_hy3() -> None:
    class IrrelevantFetcher:
        def fetch(self, url: str) -> str:
            return "<html><body><h1 id='other'>Other</h1><p>Unrelated content.</p></body></html>"

    service = DeepResearchService(
        discovery=FakeDiscovery(),
        fetcher=IrrelevantFetcher(),
        extractor=DocumentExtractor(),
        analyzer=FakeAnalyzer(),
    )

    report = service.research(
        ResearchRequest(
            question="如何配置 timeout？",
            technology="Acme SDK",
            official_domain="docs.acme.example",
        )
    )

    result = report.to_dict()
    assert result["status"] == "insufficient_evidence"
    assert result["key_findings"] == []
    assert result["sources"]
    assert any("未覆盖" in item for item in result["uncertainties"])


def test_service_uses_official_documentation_before_release_notes() -> None:
    class StagedDiscovery:
        def __init__(self) -> None:
            self.calls: list[str] = []

        def discover(self, request: ResearchRequest) -> list[DocumentCandidate]:
            raise AssertionError("The staged discovery API should be used.")

        def discover_primary(
            self,
            request: ResearchRequest,
            plan: object,
        ) -> list[DocumentCandidate]:
            self.calls.append("primary")
            return [
                DocumentCandidate(
                    url="https://docs.acme.example/guide",
                    source_kind="official_docs",
                    verification="user_confirmed_domain",
                )
            ]

        def discover_supplemental(
            self,
            request: ResearchRequest,
            plan: object,
        ) -> list[DocumentCandidate]:
            self.calls.append("supplemental")
            return [
                DocumentCandidate(
                    url="https://docs.acme.example/releases",
                    source_kind="release_notes",
                    verification="user_confirmed_domain",
                )
            ]

    class StagedFetcher:
        def __init__(self) -> None:
            self.urls: list[str] = []

        def fetch(self, url: str) -> str:
            self.urls.append(url)
            if url.endswith("/releases"):
                return """
                <html><body><h1 id="latest">Latest release</h1>
                <p>The current stable release is v3.2.1.</p></body></html>
                """
            return """
            <html><body><h1 id="configuration">Timeout configuration</h1>
            <p>configure_client supports timeout.</p></body></html>
            """

    discovery = StagedDiscovery()
    fetcher = StagedFetcher()
    service = DeepResearchService(
        discovery=discovery,
        fetcher=fetcher,
        extractor=DocumentExtractor(),
        analyzer=FakeAnalyzer(),
    )

    report = service.research(
        ResearchRequest(
            question="How do I configure timeout?",
            technology="Acme SDK",
            official_domain="docs.acme.example",
            max_sources=2,
        )
    )

    assert discovery.calls == ["primary", "supplemental"]
    assert fetcher.urls == [
        "https://docs.acme.example/guide",
        "https://docs.acme.example/releases",
    ]
    assert [source.source_id for source in report.sources] == ["source-1", "source-2"]
    assert report.stable_version_evidence is not None
    assert report.stable_version_evidence.source_id == "source-2"


def test_service_uses_confirmed_supplement_only_when_official_docs_are_insufficient() -> None:
    class StagedDiscovery:
        def discover(self, request: ResearchRequest) -> list[DocumentCandidate]:
            raise AssertionError("The staged discovery API should be used.")

        def discover_primary(
            self,
            request: ResearchRequest,
            plan: object,
        ) -> list[DocumentCandidate]:
            return [
                DocumentCandidate(
                    url="https://docs.acme.example/releases",
                    source_kind="release_notes",
                    verification="user_confirmed_domain",
                )
            ]

        def discover_supplemental(
            self,
            request: ResearchRequest,
            plan: object,
        ) -> list[DocumentCandidate]:
            return []

    class SupplementFetcher:
        def __init__(self) -> None:
            self.urls: list[str] = []

        def fetch(self, url: str) -> str:
            self.urls.append(url)
            if url.endswith("/releases"):
                return """
                <html><body><h1 id="latest">Latest release</h1>
                <p>The current stable release is v3.2.1.</p></body></html>
                """
            return """
            <html><body><h1 id="guide">Timeout configuration</h1>
            <p>configure_client supports timeout.</p></body></html>
            """

    fetcher = SupplementFetcher()
    service = DeepResearchService(
        discovery=StagedDiscovery(),
        fetcher=fetcher,
        extractor=DocumentExtractor(),
        analyzer=FakeAnalyzer(),
    )

    report = service.research(
        ResearchRequest(
            question="How do I configure timeout?",
            technology="Acme SDK",
            official_domain="docs.acme.example",
            trusted_supplement_urls=("https://trusted.example/acme-timeout",),
            max_sources=2,
        )
    )

    assert fetcher.urls == [
        "https://docs.acme.example/releases",
        "https://trusted.example/acme-timeout",
    ]
    assert [source.source_kind for source in report.sources] == [
        "release_notes",
        "trusted_technical",
    ]
    assert report.sources[1].verification == "user_confirmed_supplement"


def test_service_does_not_use_confirmed_supplement_when_official_docs_are_readable() -> None:
    class StagedDiscovery:
        def discover(self, request: ResearchRequest) -> list[DocumentCandidate]:
            raise AssertionError("The staged discovery API should be used.")

        def discover_primary(
            self,
            request: ResearchRequest,
            plan: object,
        ) -> list[DocumentCandidate]:
            return [
                DocumentCandidate(
                    url="https://docs.acme.example/guide",
                    source_kind="official_docs",
                    verification="user_confirmed_domain",
                )
            ]

        def discover_supplemental(
            self,
            request: ResearchRequest,
            plan: object,
        ) -> list[DocumentCandidate]:
            return []

    class Fetcher:
        def __init__(self) -> None:
            self.urls: list[str] = []

        def fetch(self, url: str) -> str:
            self.urls.append(url)
            return """
            <html><body><h1 id="guide">Timeout configuration</h1>
            <p>configure_client supports timeout.</p></body></html>
            """

    fetcher = Fetcher()
    service = DeepResearchService(
        discovery=StagedDiscovery(),
        fetcher=fetcher,
        extractor=DocumentExtractor(),
        analyzer=FakeAnalyzer(),
    )

    service.research(
        ResearchRequest(
            question="How do I configure timeout?",
            technology="Acme SDK",
            official_domain="docs.acme.example",
            trusted_supplement_urls=("https://trusted.example/acme-timeout",),
            max_sources=2,
        )
    )

    assert fetcher.urls == ["https://docs.acme.example/guide"]


def test_service_finds_same_domain_api_documentation_before_release_notes() -> None:
    class StagedDiscovery:
        def __init__(self) -> None:
            self.calls: list[str] = []

        def discover(self, request: ResearchRequest) -> list[DocumentCandidate]:
            raise AssertionError("The staged discovery API should be used.")

        def discover_primary(
            self,
            request: ResearchRequest,
            plan: object,
        ) -> list[DocumentCandidate]:
            self.calls.append("primary")
            return [
                DocumentCandidate(
                    url="https://docs.acme.example/overview",
                    source_kind="official_docs",
                    verification="user_confirmed_url",
                )
            ]

        def discover_documentation_fallback(
            self,
            request: ResearchRequest,
            plan: object,
        ) -> list[DocumentCandidate]:
            self.calls.append("documentation_fallback")
            return [
                DocumentCandidate(
                    url="https://docs.acme.example/api/timeout",
                    source_kind="api_reference",
                    verification="same_domain_as_confirmed_url",
                )
            ]

        def discover_supplemental(
            self,
            request: ResearchRequest,
            plan: object,
        ) -> list[DocumentCandidate]:
            self.calls.append("supplemental")
            return [
                DocumentCandidate(
                    url="https://docs.acme.example/releases",
                    source_kind="release_notes",
                    verification="same_domain_as_confirmed_url",
                )
            ]

    class Fetcher:
        def __init__(self) -> None:
            self.urls: list[str] = []

        def fetch(self, url: str) -> str:
            self.urls.append(url)
            if url.endswith("/overview"):
                return "<html><body><h1>Overview</h1><p>General introduction.</p></body></html>"
            if url.endswith("/api/timeout"):
                return "<html><body><h1 id='timeout'>Timeout API</h1><p>configure_client supports timeout.</p></body></html>"
            return "<html><body><h1>Release</h1><p>The current stable release is v3.0.0.</p></body></html>"

    discovery = StagedDiscovery()
    fetcher = Fetcher()
    report = DeepResearchService(
        discovery=discovery,
        fetcher=fetcher,
        extractor=DocumentExtractor(),
        analyzer=FakeAnalyzer(),
    ).research(
        ResearchRequest(
            question="How do I configure timeout?",
            technology="Acme SDK",
            official_docs_url="https://docs.acme.example/overview",
            max_sources=3,
        )
    )

    assert discovery.calls == [
        "primary",
        "documentation_fallback",
        "supplemental",
    ]
    assert fetcher.urls == [
        "https://docs.acme.example/overview",
        "https://docs.acme.example/api/timeout",
        "https://docs.acme.example/releases",
    ]
    assert [source.source_kind for source in report.sources] == [
        "api_reference",
        "release_notes",
    ]


def test_supplemental_discovery_failure_keeps_primary_report() -> None:
    class StagedDiscovery:
        def discover(self, request: ResearchRequest) -> list[DocumentCandidate]:
            raise AssertionError("The staged discovery API should be used.")

        def discover_primary(
            self,
            request: ResearchRequest,
            plan: object,
        ) -> list[DocumentCandidate]:
            return [
                DocumentCandidate(
                    url="https://docs.acme.example/guide",
                    source_kind="official_docs",
                    verification="user_confirmed_url",
                )
            ]

        def discover_supplemental(
            self,
            request: ResearchRequest,
            plan: object,
        ) -> list[DocumentCandidate]:
            raise DiscoveryError("search results were unavailable")

    service = DeepResearchService(
        discovery=StagedDiscovery(),
        fetcher=FakeFetcher(),
        extractor=DocumentExtractor(),
        analyzer=FakeAnalyzer(),
    )

    report = service.research(
        ResearchRequest(
            question="How do I configure timeout?",
            technology="Acme SDK",
            official_docs_url="https://docs.acme.example/guide",
        )
    )

    assert report.sources
    assert report.sources[0].source_kind == "official_docs"
    assert any(
        "Supplemental source discovery failed" in warning
        for warning in report.warnings
    )


def test_service_runs_one_evidence_gap_follow_up_and_reports_coverage() -> None:
    class FollowUpDiscovery:
        def __init__(self) -> None:
            self.follow_up_goals: tuple[str, ...] = ()

        def discover(self, request: ResearchRequest) -> list[DocumentCandidate]:
            return [
                DocumentCandidate(
                    url="https://docs.acme.example/overview",
                    source_kind="official_docs",
                    verification="user_confirmed_domain",
                )
            ]

        def discover_follow_up(
            self,
            request: ResearchRequest,
            plan: object,
            uncovered_goals: tuple[str, ...],
        ) -> list[DocumentCandidate]:
            self.follow_up_goals = uncovered_goals
            return [
                DocumentCandidate(
                    url="https://docs.acme.example/api/timeout",
                    source_kind="api_reference",
                    verification="user_confirmed_domain",
                )
            ]

    class FollowUpFetcher:
        def fetch(self, url: str) -> str:
            if url.endswith("/overview"):
                return "<html><body><h1>Overview</h1><p>Acme SDK overview.</p></body></html>"
            return "<html><body><h1 id='timeout'>Timeout</h1><p>configure_client supports timeout.</p></body></html>"

    class EvidenceGapAnalyzer:
        def analyze(
            self,
            request: ResearchRequest,
            sources: tuple[EvidenceSource, ...],
        ) -> ResearchSynthesis:
            first_section = sources[0].sections[0]
            if len(sources) == 1:
                return ResearchSynthesis(
                    summary="现有页面未覆盖 timeout。",
                    version_basis="结论仅基于已抓取的概览页面。",
                    key_findings=(),
                    uncertainties=("timeout 文档尚未找到。",),
                    next_steps=(),
                    summary_evidence_quotes=(first_section.text,),
                    version_basis_evidence_quotes=(first_section.text,),
                )
            timeout_source = sources[-1]
            timeout_section = timeout_source.sections[0]
            return ResearchSynthesis(
                summary="Timeout 已找到官方 API 证据。",
                version_basis="结论基于已抓取的 API 页面。",
                key_findings=(
                    ResearchFinding(
                        claim="configure_client 支持 timeout。",
                        classification="fact",
                        source_ids=(timeout_source.source_id,),
                        evidence_quotes=(timeout_section.text,),
                    ),
                ),
                uncertainties=(),
                next_steps=(),
                summary_evidence_quotes=(timeout_section.text,),
                version_basis_evidence_quotes=(timeout_section.text,),
            )

    discovery = FollowUpDiscovery()
    report = DeepResearchService(
        discovery=discovery,
        fetcher=FollowUpFetcher(),
        extractor=DocumentExtractor(),
        analyzer=EvidenceGapAnalyzer(),
    ).research(
        ResearchRequest(
            question="How do I configure timeout?",
            technology="Acme SDK",
            official_domain="acme.example",
            max_sources=2,
        )
    )

    assert discovery.follow_up_goals
    assert report.status == "success"
    assert len(report.sources) == 2
    assert report.research_stats["research_rounds"] == 2
    assert report.research_stats["follow_up_attempted"] is True
    assert report.research_stats["follow_up_added_sources"] == 1
    assert report.research_stats["goal_coverage"]


def test_service_returns_insufficient_evidence_when_analysis_citations_fail() -> None:
    class InvalidCitationAnalyzer:
        def analyze(
            self,
            request: ResearchRequest,
            sources: tuple[EvidenceSource, ...],
        ) -> ResearchSynthesis:
            raise ResearchAnalysisError("model did not provide exact quotes")

    report = DeepResearchService(
        discovery=FakeDiscovery(),
        fetcher=FakeFetcher(),
        extractor=DocumentExtractor(),
        analyzer=InvalidCitationAnalyzer(),
    ).research(
        ResearchRequest(
            question="How do I configure timeout?",
            technology="Acme SDK",
        )
    )

    assert report.status == "insufficient_evidence"
    assert report.sources
    assert report.key_findings == ()
    assert any("verified citations" in warning for warning in report.warnings)
    assert any("逐字验证" in item for item in report.uncertainties)


def test_service_recovers_verified_findings_from_individual_sources() -> None:
    class TwoSourceDiscovery:
        def discover(self, request: ResearchRequest) -> list[DocumentCandidate]:
            return [
                DocumentCandidate(
                    url="https://docs.acme.example/first",
                    source_kind="official_docs",
                    verification="user_confirmed_domain",
                ),
                DocumentCandidate(
                    url="https://docs.acme.example/second",
                    source_kind="api_reference",
                    verification="user_confirmed_domain",
                ),
            ]

    class TwoSourceFetcher:
        def fetch(self, url: str) -> str:
            name = "first" if url.endswith("/first") else "second"
            return f"<html><body><h1>{name}</h1><p>{name} supports timeout.</p></body></html>"

    class PartialRecoveryAnalyzer:
        def analyze(
            self,
            request: ResearchRequest,
            sources: tuple[EvidenceSource, ...],
        ) -> ResearchSynthesis:
            if len(sources) > 1:
                raise ResearchAnalysisError("combined response was invalid")
            source = sources[0]
            section = source.sections[0]
            return ResearchSynthesis(
                summary="单页证据可验证。",
                version_basis="基于单页正文。",
                key_findings=(
                    ResearchFinding(
                        claim=f"{source.title} supports timeout.",
                        classification="fact",
                        source_ids=(source.source_id,),
                        evidence_quotes=(section.text,),
                    ),
                ),
                uncertainties=(),
                next_steps=(),
                summary_evidence_quotes=(section.text,),
                version_basis_evidence_quotes=(section.text,),
            )

    report = DeepResearchService(
        discovery=TwoSourceDiscovery(),
        fetcher=TwoSourceFetcher(),
        extractor=DocumentExtractor(),
        analyzer=PartialRecoveryAnalyzer(),
    ).research(
        ResearchRequest(
            question="How do I configure timeout?",
            technology="Acme SDK",
            max_sources=2,
        )
    )

    assert report.status == "success"
    assert len(report.key_findings) == 2
    assert report.research_stats["analysis_recovery_sources"] == 2
    assert any("Combined evidence analysis" in warning for warning in report.warnings)
