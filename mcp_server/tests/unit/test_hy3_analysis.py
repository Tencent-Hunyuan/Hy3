import pytest
from types import SimpleNamespace

import hy3_dev_mcp.features.deep_research.hy3_analysis as hy3_analysis
from hy3_dev_mcp.features.deep_research.hy3_analysis import (
    Hy3ResearchAnalyzer,
    ResearchAnalysisError,
    _parse_synthesis,
)
from hy3_dev_mcp.features.deep_research.schemas import (
    DocumentSection,
    EvidenceSource,
    ResearchRequest,
)


def _source() -> EvidenceSource:
    return EvidenceSource(
        source_id="source-1",
        title="Acme SDK Documentation",
        url="https://docs.acme.example/sdk",
        retrieved_at="2026-07-28T00:00:00+00:00",
        version="2.4.0",
        updated_at=None,
        verification="user_confirmed_domain",
        source_kind="official_docs",
        sections=(
            DocumentSection(
                heading="Configuration",
                anchor="configuration",
                text="configure_client supports timeout.",
            ),
        ),
    )


def _response(
    findings: str,
    *,
    summary_evidence_quotes: str = '["configure_client supports timeout."]',
    version_basis_evidence_quotes: str = '["configure_client supports timeout."]',
) -> str:
    return f"""
    {{
      "summary": "配置可用。",
      "summary_evidence_quotes": {summary_evidence_quotes},
      "version_basis": "页面说明版本为 2.4.0。",
      "version_basis_evidence_quotes": {version_basis_evidence_quotes},
      "key_findings": {findings},
      "uncertainties": [],
      "next_steps": []
    }}
    """


def test_synthesis_rejects_findings_without_verified_source_ids() -> None:
    response = _response(
        """[
        {
          "claim": "configure_client 支持 timeout。",
          "classification": "fact",
          "source_ids": ["invented-source"],
          "section_anchors": ["configuration"],
          "evidence_quotes": ["configure_client supports timeout."]
        }
      ]"""
    )

    with pytest.raises(ResearchAnalysisError):
        _parse_synthesis(response, (_source(),))


def test_synthesis_keeps_only_verified_sources() -> None:
    response = _response(
        """[
        {
          "claim": "configure_client 支持 timeout。",
          "classification": "fact",
          "source_ids": ["source-1", "invented-source"],
          "section_anchors": ["configuration"],
          "evidence_quotes": ["configure_client supports timeout."]
        }
      ]"""
    ).replace(
        '"uncertainties": [],\n      "next_steps": []',
        '"uncertainties": ["未验证旧版本行为。"],\n      "next_steps": ["使用 timeout=30 验证。"]',
    )

    synthesis = _parse_synthesis(response, (_source(),))

    assert synthesis.key_findings[0].source_ids == ("source-1",)
    assert synthesis.uncertainties == ("未验证旧版本行为。",)


def test_synthesis_discards_anchors_not_in_document_evidence() -> None:
    response = _response(
        """[
        {
          "claim": "configure_client 支持 timeout。",
          "classification": "fact",
          "source_ids": ["source-1"],
          "section_anchors": ["configuration", "invented-anchor"],
          "evidence_quotes": ["configure_client supports timeout."]
        }
      ]"""
    )

    synthesis = _parse_synthesis(response, (_source(),))

    assert synthesis.key_findings[0].section_anchors == ("configuration",)


def test_synthesis_rejects_claims_without_an_exact_evidence_quote() -> None:
    response = _response(
        """[
        {
          "claim": "configure_client 支持 timeout。",
          "classification": "fact",
          "source_ids": ["source-1"],
          "section_anchors": ["configuration"],
          "evidence_quotes": ["This wording does not occur in the document."]
        }
      ]"""
    )

    with pytest.raises(ResearchAnalysisError):
        _parse_synthesis(response, (_source(),))


def test_synthesis_rejects_a_non_object_json_response() -> None:
    with pytest.raises(ResearchAnalysisError):
        _parse_synthesis('["not", "an", "object"]', (_source(),))


def test_synthesis_rejects_non_list_findings() -> None:
    response = _response('{"claim": "not a list"}')

    with pytest.raises(ResearchAnalysisError):
        _parse_synthesis(response, (_source(),))


def test_synthesis_uses_only_sources_that_contain_an_evidence_quote() -> None:
    second_source = EvidenceSource(
        source_id="source-2",
        title="Other page",
        url="https://docs.acme.example/other",
        retrieved_at="2026-07-28T00:00:00+00:00",
        version="2.4.0",
        updated_at=None,
        verification="user_confirmed_domain",
        source_kind="official_docs",
        sections=(
            DocumentSection(
                heading="Other",
                anchor="other",
                text="This source does not mention the timeout setting.",
            ),
        ),
    )
    response = _response(
        """[
        {
          "claim": "configure_client 支持 timeout。",
          "classification": "fact",
          "source_ids": ["source-1", "source-2"],
          "section_anchors": ["configuration", "other"],
          "evidence_quotes": ["configure_client supports timeout."]
        }
      ]"""
    ).replace(
        '"uncertainties": [],\n      "next_steps": []',
        '"uncertainties": "invalid",\n      "next_steps": "invalid"',
    )

    synthesis = _parse_synthesis(response, (_source(), second_source))

    assert synthesis.key_findings[0].source_ids == ("source-1",)
    assert synthesis.key_findings[0].section_anchors == ("configuration",)
    assert synthesis.uncertainties == ()
    assert synthesis.next_steps == ()


@pytest.mark.parametrize(
    ("field_name", "quotes"),
    [
        ("summary_evidence_quotes", '["not in source"]'),
        ("version_basis_evidence_quotes", "[]"),
    ],
)
def test_synthesis_rejects_summary_or_version_basis_without_evidence(
    field_name: str,
    quotes: str,
) -> None:
    response = _response(
        """[
        {
          "claim": "configure_client 支持 timeout。",
          "classification": "fact",
          "source_ids": ["source-1"],
          "section_anchors": ["configuration"],
          "evidence_quotes": ["configure_client supports timeout."]
        }
      ]"""
    )
    response = response.replace(
        f'"{field_name}": ["configure_client supports timeout."]',
        f'"{field_name}": {quotes}',
    )

    with pytest.raises(ResearchAnalysisError, match="summary or version basis"):
        _parse_synthesis(response, (_source(),))


def test_synthesis_accepts_zero_width_and_whitespace_variants() -> None:
    response = _response(
        """[
        {
          "claim": "configure_client 支持 timeout。",
          "classification": "fact",
          "source_ids": ["source-1"],
          "section_anchors": ["configuration"],
          "evidence_quotes": ["configure_client \u200b supports   timeout."]
        }
      ]""",
        summary_evidence_quotes='["configure_client \\u200b supports   timeout."]',
        version_basis_evidence_quotes='["\\"version\\": \\"2.4.0\\""]',
    )

    synthesis = _parse_synthesis(response, (_source(),))

    assert synthesis.key_findings[0].evidence_quotes
    assert synthesis.summary_evidence_quotes
    assert synthesis.version_basis_evidence_quotes == ('"version": "2.4.0"',)


def test_synthesis_rejects_fabricated_source_metadata() -> None:
    response = _response(
        """[
        {
          "claim": "configure_client supports timeout.",
          "classification": "fact",
          "source_ids": ["source-1"],
          "section_anchors": ["configuration"],
          "evidence_quotes": ["configure_client supports timeout."]
        }
      ]""",
        version_basis_evidence_quotes='["\\"version\\": \\"9.9.9\\""]',
    )

    with pytest.raises(ResearchAnalysisError, match="summary or version basis"):
        _parse_synthesis(response, (_source(),))


def test_synthesis_accepts_an_evidence_backed_no_answer_result() -> None:
    response = _response("[]").replace(
        '"summary": "配置可用。"',
        '"summary": "已读文档未覆盖这个问题。"',
    ).replace(
        '"uncertainties": [],',
        '"uncertainties": ["文档未覆盖该问题。"],',
    )

    synthesis = _parse_synthesis(response, (_source(),))

    assert synthesis.key_findings == ()
    assert synthesis.uncertainties == ("文档未覆盖该问题。",)


def test_analyzer_repairs_one_invalid_evidence_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    invalid = _response("[]", summary_evidence_quotes="[]")
    repaired = _response("[]").replace(
        '"uncertainties": [],',
        '"uncertainties": ["文档未覆盖该问题。"],',
    )

    class FakeCompletions:
        def __init__(self) -> None:
            self.calls: list[dict[str, object]] = []
            self.responses = [invalid, repaired]

        def create(self, **kwargs: object) -> SimpleNamespace:
            self.calls.append(kwargs)
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=self.responses.pop(0)))]
            )

    completions = FakeCompletions()
    analyzer = object.__new__(Hy3ResearchAnalyzer)
    analyzer._client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    analyzer._model = "hy3"
    request = ResearchRequest(question="Does the document cover timeout?", technology="Acme SDK")

    synthesis = analyzer.analyze(request, (_source(),))

    assert synthesis.uncertainties == ("文档未覆盖该问题。",)
    assert len(completions.calls) == 2
    assert "Prior response:" in completions.calls[1]["messages"][1]["content"]
