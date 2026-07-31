"""Hy3 synthesis for evidence-backed documentation research."""

from __future__ import annotations

import json
import re
import unicodedata
from typing import Protocol

from openai import OpenAI

from hy3_dev_mcp.features.deep_research.schemas import (
    EvidenceSource,
    ResearchFinding,
    ResearchRequest,
    ResearchSynthesis,
)


class ResearchAnalyzer(Protocol):
    """Produces a research synthesis from verified document evidence."""

    def analyze(
        self,
        request: ResearchRequest,
        sources: tuple[EvidenceSource, ...],
    ) -> ResearchSynthesis:
        """Analyze evidence without relying on unstated knowledge."""


class Hy3ResearchAnalyzer:
    """Call a Hy3 OpenAI-compatible API for structured document analysis."""

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        timeout_seconds: float,
    ) -> None:
        self._client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout_seconds,
            max_retries=1,
        )
        self._model = model

    def analyze(
        self,
        request: ResearchRequest,
        sources: tuple[EvidenceSource, ...],
    ) -> ResearchSynthesis:
        """Return a source-restricted JSON synthesis from Hy3."""
        prompt = _build_prompt(request, sources)
        try:
            response = self._client.chat.completions.create(
                model=self._model,
                temperature=0.1,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a documentation research analyst. Use only the "
                            "provided document evidence. Do not use outside knowledge "
                            "or invent APIs, versions, links, source IDs, or anchors."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
            )
        except Exception as error:
            raise ResearchAnalysisError(
                "Hy3 analysis request failed. Check HY3 API configuration and connectivity."
            ) from error

        content = response.choices[0].message.content or ""
        try:
            return _parse_synthesis(content, sources)
        except ResearchAnalysisError:
            repaired = self._repair_response(request, sources, content)
            try:
                return _parse_synthesis(repaired, sources)
            except ResearchAnalysisError as repair_error:
                raise ResearchAnalysisError(
                    "Hy3 response did not satisfy the required verified evidence format."
                ) from repair_error

    def _repair_response(
        self,
        request: ResearchRequest,
        sources: tuple[EvidenceSource, ...],
        response_content: str,
    ) -> str:
        """Ask Hy3 to repair its JSON without changing the supplied evidence."""
        try:
            response = self._client.chat.completions.create(
                model=self._model,
                temperature=0,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Return only a corrected JSON research response. Use only "
                            "the supplied evidence; do not add facts, links, source IDs, "
                            "or quotes that are absent from it."
                        ),
                    },
                    {
                        "role": "user",
                        "content": _build_repair_prompt(
                            request,
                            sources,
                            response_content,
                        ),
                    },
                ],
            )
        except Exception as error:
            raise ResearchAnalysisError(
                "Hy3 analysis response repair failed."
            ) from error
        return response.choices[0].message.content or ""


class ResearchAnalysisError(RuntimeError):
    """Raised when Hy3 analysis cannot produce a valid evidence-backed response."""


def _build_prompt(
    request: ResearchRequest,
    sources: tuple[EvidenceSource, ...],
) -> str:
    evidence = [source.to_prompt_payload() for source in sources]
    requested_version = request.version or "Not specified"
    return f"""
Research question: {request.question}
Technology: {request.technology}
Requested version: {requested_version}

Use only this evidence JSON:
{json.dumps(evidence, ensure_ascii=False)}

Return exactly one JSON object with this shape:
{{
  "summary": "direct answer in Chinese",
  "summary_evidence_quotes": ["exact text copied from a supplied source section"],
  "version_basis": "state which version/current-document assumption was used",
  "version_basis_evidence_quotes": ["exact text copied from a supplied source section"],
  "key_findings": [
    {{
      "claim": "a concise finding in Chinese",
       "classification": "fact | inference | version_difference",
       "source_ids": ["source-1"],
       "section_anchors": ["optional-real-anchor"],
       "evidence_quotes": ["exact text copied from a supplied source section"]
    }}
  ],
  "uncertainties": ["items not supported, version ambiguity, or source disagreement"],
  "next_steps": ["optional verification or action"]
}}

Rules:
1. Every finding must reference one or more supplied source_ids.
2. summary and version_basis must each include one or more corresponding
   evidence quote copied from a supplied source section or source metadata.
3. Every finding must include one or more evidence_quotes copied exactly from a
   section belonging to one of its source_ids. Do not paraphrase a quote.
4. Use "fact" only for text explicitly supported by the evidence.
5. Use "inference" only when clearly marked as a reasoned conclusion.
6. If the requested version is absent, unclear, or differs from the evidence, say so in uncertainties.
7. Do not claim that a page is current unless the evidence explicitly supports that claim.
8. When the evidence does not answer the question, return an empty key_findings list,
   state that limitation in summary and uncertainties, and cite the inspected evidence.
""".strip()


def _build_repair_prompt(
    request: ResearchRequest,
    sources: tuple[EvidenceSource, ...],
    response_content: str,
) -> str:
    return f"""
The prior response failed evidence validation. Correct its JSON using only the
evidence below. Preserve a direct answer where supported, but return an empty
key_findings list and an uncertainty when it is not supported.

Research question: {request.question}

Evidence JSON:
{json.dumps([source.to_prompt_payload() for source in sources], ensure_ascii=False)}

Prior response:
{response_content}

Required corrections:
1. Return exactly one JSON object matching the original requested schema.
2. summary_evidence_quotes and version_basis_evidence_quotes must each contain
   at least one exact quote from a supplied section or source metadata.
3. Every finding needs valid source_ids and exact evidence_quotes from those sources.
4. Do not introduce external knowledge or change the evidence source set.
""".strip()


def _parse_synthesis(
    content: str,
    sources: tuple[EvidenceSource, ...],
) -> ResearchSynthesis:
    try:
        data = json.loads(_extract_json_object(content))
    except json.JSONDecodeError as error:
        raise ResearchAnalysisError(
            "Hy3 returned an invalid structured research response."
        ) from error
    if not isinstance(data, dict):
        raise ResearchAnalysisError("Hy3 returned an invalid structured research response.")

    valid_source_ids = {source.source_id for source in sources}
    valid_anchors = {
        source.source_id: {
            section.anchor for section in source.sections if section.anchor
        }
        for source in sources
    }
    source_text = {
        source.source_id: tuple(section.text for section in source.sections)
        for source in sources
    }
    source_metadata = tuple(
        json.dumps(source.to_prompt_payload(), ensure_ascii=False)
        for source in sources
    )
    findings: list[ResearchFinding] = []
    raw_findings = data.get("key_findings", [])
    if not isinstance(raw_findings, list):
        raise ResearchAnalysisError("Hy3 response has an invalid key_findings value.")
    for raw_finding in raw_findings:
        if not isinstance(raw_finding, dict):
            continue
        source_ids = tuple(
            source_id
            for source_id in _string_items(raw_finding.get("source_ids", []))
            if source_id in valid_source_ids
        )
        if not source_ids:
            continue

        classification = raw_finding.get("classification", "fact")
        if classification not in {"fact", "inference", "version_difference"}:
            classification = "inference"

        claim = str(raw_finding.get("claim", "")).strip()
        if not claim:
            continue

        evidence_quotes = tuple(
            dict.fromkeys(
                quote
                for quote in _string_items(raw_finding.get("evidence_quotes", []))
                if any(
                    evidence_quote_matches(quote, section_text)
                    for source_id in source_ids
                    for section_text in source_text[source_id]
                )
            )
        )
        if not evidence_quotes:
            continue
        evidence_source_ids = tuple(
            source_id
            for source_id in source_ids
            if any(
                evidence_quote_matches(quote, section_text)
                for quote in evidence_quotes
                for section_text in source_text[source_id]
            )
        )
        valid_finding_anchors = tuple(
            anchor
            for anchor in _string_items(raw_finding.get("section_anchors", []))
            if any(
                anchor in valid_anchors[source_id]
                for source_id in evidence_source_ids
            )
        )
        findings.append(
            ResearchFinding(
                claim=claim,
                classification=classification,
                source_ids=evidence_source_ids,
                section_anchors=valid_finding_anchors,
                evidence_quotes=evidence_quotes,
            )
        )

    summary = str(data.get("summary", "")).strip()
    version_basis = str(data.get("version_basis", "")).strip()
    if not summary or not version_basis:
        raise ResearchAnalysisError(
            "Hy3 response omitted the required summary or version basis."
        )
    summary_evidence_quotes = _verified_quotes(
        data.get("summary_evidence_quotes", []),
        tuple(section_text for sections in source_text.values() for section_text in sections)
        + source_metadata,
    )
    version_basis_evidence_quotes = _verified_quotes(
        data.get("version_basis_evidence_quotes", []),
        tuple(section_text for sections in source_text.values() for section_text in sections)
        + source_metadata,
    )
    if not summary_evidence_quotes or not version_basis_evidence_quotes:
        raise ResearchAnalysisError(
            "Hy3 response omitted verified evidence for the summary or version basis."
        )
    uncertainties = _string_items(data.get("uncertainties", []))
    if not findings and not uncertainties:
        raise ResearchAnalysisError(
            "Hy3 response did not produce findings or explain the evidence gap."
        )

    return ResearchSynthesis(
        summary=summary,
        version_basis=version_basis,
        key_findings=tuple(findings),
        uncertainties=uncertainties,
        next_steps=_string_items(data.get("next_steps", [])),
        summary_evidence_quotes=summary_evidence_quotes,
        version_basis_evidence_quotes=version_basis_evidence_quotes,
    )


def _extract_json_object(content: str) -> str:
    stripped = content.strip()
    if stripped.startswith("```"):
        stripped = stripped.split("\n", 1)[1] if "\n" in stripped else ""
        stripped = stripped.rsplit("```", 1)[0].strip()

    start = stripped.find("{")
    end = stripped.rfind("}")
    if start < 0 or end < start:
        raise ResearchAnalysisError("No JSON object found in Hy3 response.")
    return stripped[start : end + 1]


def _string_items(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(
        item.strip()
        for item in value
        if isinstance(item, str) and item.strip()
    )


def _verified_quotes(
    value: object,
    evidence_text: tuple[str, ...],
) -> tuple[str, ...]:
    return tuple(
        dict.fromkeys(
            quote
            for quote in _string_items(value)
            if any(evidence_quote_matches(quote, text) for text in evidence_text)
        )
    )


def evidence_quote_matches(quote: str, evidence: str) -> bool:
    """Match source quotes despite harmless Unicode and whitespace differences."""
    normalized_quote = _normalize_evidence_text(quote)
    normalized_evidence = _normalize_evidence_text(evidence)
    if normalized_quote in normalized_evidence:
        return True
    return _compact_evidence_text(normalized_quote) in _compact_evidence_text(
        normalized_evidence
    )


def _normalize_evidence_text(value: str) -> str:
    value = unicodedata.normalize("NFKC", value)
    value = re.sub(r"[\u200b-\u200f\u2060\ufeff]", "", value)
    return re.sub(r"\s+", " ", value).strip()


def _compact_evidence_text(value: str) -> str:
    return re.sub(r"\s+", "", value)
