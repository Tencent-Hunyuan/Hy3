"""Hy3 structured synthesis for code-change risk review."""

from __future__ import annotations

import json
from typing import Protocol

from openai import OpenAI

from hy3_dev_mcp.features.code_change_review.redaction import redacted_text
from hy3_dev_mcp.features.code_change_review.schemas import (
    ReviewContext,
    ReviewFinding,
    ReviewSynthesis,
)

_SEVERITY_ORDER = {"阻塞": 0, "重要": 1, "一般": 2, "建议": 3}


class CodeReviewAnalyzer(Protocol):
    """Produces evidence-backed code review findings from diff context."""

    def review(self, context: ReviewContext) -> ReviewSynthesis:
        """Analyze diff, context, and read-only check outputs."""


class Hy3CodeReviewAnalyzer:
    """Call a Hy3 OpenAI-compatible API for code-change review."""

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
            max_retries=0,
        )
        self._model = model

    def review(self, context: ReviewContext) -> ReviewSynthesis:
        """Return a structured Chinese review report from Hy3."""
        try:
            response = self._client.chat.completions.create(
                model=self._model,
                temperature=0,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "你是严格的代码审查者。只能基于用户提供的 Git diff、"
                            "项目上下文和只读检查输出审查风险。不要编造文件、行号、"
                            "测试结果或 API。没有明确风险时，不要为了凑数制造问题。"
                        ),
                    },
                    {"role": "user", "content": _review_prompt(context)},
                ],
            )
        except Exception as error:
            raise ReviewAnalysisError(
                "Hy3 code review request failed. Check HY3 API configuration and connectivity."
            ) from error
        content = response.choices[0].message.content or ""
        return _parse_review(content, context)


class ReviewAnalysisError(RuntimeError):
    """Raised when Hy3 fails to produce a valid review result."""


def _review_prompt(context: ReviewContext) -> str:
    return f"""
请审查下面这次 Git 代码变更。

证据 JSON：
{json.dumps(context.to_prompt_payload(), ensure_ascii=False)}

请只返回一个 JSON 对象：
{{
  "summary": "中文摘要；如果没有明确问题，说明未发现阻塞性风险和剩余验证边界",
  "findings": [
    {{
      "severity": "阻塞 | 重要 | 一般 | 建议",
      "title": "简短问题标题",
      "path": "项目相对路径",
      "line": 12,
      "evidence": "必须来自 diff、上下文或检查输出的具体证据",
      "impact": "可能影响",
      "minimal_fix": "最小修复方向",
      "test_suggestion": "仅在这个具体风险需要验证时填写；否则为空"
    }}
  ],
  "remaining_validation_boundaries": ["真实端到端、未执行的测试或静态分析边界"]
}}

审查重点：
1. 功能正确性、边界条件、空值、异常路径和返回值变化。
2. 调用方、配置、数据格式、环境变量和接口兼容性。
3. 安全与稳定性，包括敏感信息泄露、危险命令、输入校验、超时和资源限制。
4. 测试缺口，但只有存在具体风险时才作为 finding。
5. 无关格式化、意外文件、大段重写等变更范围风险。

规则：
1. finding 必须关联到 evidence JSON 中出现的路径和证据。
2. 不能把“建议增加测试”作为没有明确风险时的泛泛问题。
3. 没有明确风险时 findings 返回空数组。
4. 按严重程度排序：阻塞、重要、一般、建议。
5. file_change_summaries 是完整变更清单；本次证据会分批完整审查，不存在被省略的 diff 文件。
""".strip()


def _parse_review(content: str, context: ReviewContext) -> ReviewSynthesis:
    try:
        data = json.loads(_extract_json_object(content))
    except json.JSONDecodeError as error:
        raise ReviewAnalysisError("Hy3 returned invalid structured review JSON.") from error
    if not isinstance(data, dict):
        raise ReviewAnalysisError("Hy3 returned invalid structured review JSON.")
    summary = str(data.get("summary", "")).strip()
    if not summary:
        raise ReviewAnalysisError("Hy3 review response omitted summary.")
    raw_findings = data.get("findings", [])
    if not isinstance(raw_findings, list):
        raise ReviewAnalysisError("Hy3 review response has invalid findings.")
    valid_paths = {
        file.path for file in context.changed_files
    } | {
        context.path for context in context.file_contexts
    } | {
        context.path for context in context.related_contexts
    }
    evidence_text = context.evidence_text()
    findings: list[ReviewFinding] = []
    for raw_finding in raw_findings:
        if not isinstance(raw_finding, dict):
            continue
        finding = _finding_from_dict(raw_finding)
        if not finding:
            continue
        if finding.path not in valid_paths:
            continue
        if not _evidence_supported(finding.evidence, evidence_text, finding.path):
            continue
        findings.append(finding)
    findings.sort(key=lambda item: _SEVERITY_ORDER[item.severity])
    return ReviewSynthesis(
        summary=redacted_text(summary),
        findings=tuple(findings),
        remaining_validation_boundaries=_string_items(
            data.get("remaining_validation_boundaries", [])
        ),
    )


def _finding_from_dict(data: dict[str, object]) -> ReviewFinding | None:
    severity = str(data.get("severity", "")).strip()
    if severity not in _SEVERITY_ORDER:
        return None
    title = str(data.get("title", "")).strip()
    path = str(data.get("path", "")).strip()
    evidence = str(data.get("evidence", "")).strip()
    impact = str(data.get("impact", "")).strip()
    minimal_fix = str(data.get("minimal_fix", "")).strip()
    if not all((title, path, evidence, impact, minimal_fix)):
        return None
    line = data.get("line")
    if isinstance(line, int) and line > 0:
        parsed_line = line
    else:
        parsed_line = None
    test_suggestion = data.get("test_suggestion")
    return ReviewFinding(
        severity=severity,  # type: ignore[arg-type]
        title=redacted_text(title),
        path=path,
        line=parsed_line,
        evidence=redacted_text(evidence),
        impact=redacted_text(impact),
        minimal_fix=redacted_text(minimal_fix),
        test_suggestion=(
            redacted_text(test_suggestion.strip())
            if isinstance(test_suggestion, str) and test_suggestion.strip()
            else None
        ),
    )


def _evidence_supported(evidence: str, evidence_text: str, path: str) -> bool:
    if _is_path_only_evidence(evidence, path):
        return False
    if evidence in evidence_text:
        return True
    meaningful_terms = _meaningful_terms(evidence, path)
    if not meaningful_terms:
        return False
    matches = sum(1 for term in meaningful_terms if term in evidence_text)
    return matches >= min(2, len(meaningful_terms))


def _is_path_only_evidence(evidence: str, path: str) -> bool:
    stripped = evidence.strip()
    return stripped in {path, f"a/{path}", f"b/{path}"}


def _meaningful_terms(evidence: str, path: str) -> tuple[str, ...]:
    normalized = (
        evidence.replace("，", " ")
        .replace("。", " ")
        .replace("：", " ")
        .replace(":", " ")
        .replace("(", " ")
        .replace(")", " ")
    )
    terms = []
    for term in normalized.split():
        stripped = term.strip("'\"`,;")
        if len(stripped) < 4 or stripped == path:
            continue
        if stripped.startswith(("a/", "b/")):
            continue
        terms.append(stripped)
    return tuple(dict.fromkeys(terms))


def _extract_json_object(content: str) -> str:
    stripped = content.strip()
    if stripped.startswith("```"):
        stripped = stripped.split("\n", 1)[1] if "\n" in stripped else ""
        stripped = stripped.rsplit("```", 1)[0].strip()
    start = stripped.find("{")
    end = stripped.rfind("}")
    if start < 0 or end < start:
        raise ReviewAnalysisError("No JSON object found in Hy3 review response.")
    return stripped[start : end + 1]


def _string_items(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(
        redacted_text(item.strip())
        for item in value
        if isinstance(item, str) and item.strip()
    )
