"""MCP tool registration and business handlers."""

from __future__ import annotations

from typing import Annotated, Any
from uuid import uuid4

from mcp.server.fastmcp import Context, FastMCP
from pydantic import BaseModel, Field

from .evidence_graph import build_graph, validate_evidence_graph
from .lineage import (
    merge_sources,
    validate_graph_artifact_lineage,
    validate_report_lineage,
    validate_score_context,
)
from .loaders import load_sources
from .metrics import compute_metric_differences
from .models import (
    BuildEvidenceGraphResult,
    CompareReproductionResult,
    EvidenceCitation,
    ExtractClaimsResult,
    ReliabilityScoreResult,
    RenderReportResult,
    ToolWarning,
)
from .prompts import build_structured_messages
from .renderer import render_markdown_report
from .rubric import normalize_score, rubric_payload
from .workspace import Workspace


def register_tools(server: FastMCP[Any]) -> None:
    """Register all ReproScope MCP tools."""

    @server.tool(
        name="reproscope_extract_claims",
        description=(
            "Load paper text/markdown or structured notes, then use Hy3 to extract reproducibility-relevant "
            "claims, metrics, baselines, assumptions, and missing experimental details."
        ),
    )
    async def reproscope_extract_claims(
        paper_paths: Annotated[
            list[str],
            Field(
                min_length=1,
                description=(
                    "Local paper or note files to inspect. Supported: pdf, md, txt, csv, json, jsonl, yaml, log."
                ),
            ),
        ],
        focus: Annotated[
            str | None,
            Field(description="Optional focus such as dataset shift, benchmark leakage, ablations, or metrics."),
        ] = None,
        ctx: Context | None = None,
    ) -> dict[str, Any]:
        """Extract experiment claims and reproducibility signals from paper materials."""

        app = _app_context(ctx)
        result = await extract_claims(app, paper_paths=paper_paths, focus=focus)
        return result.model_dump(mode="json")

    @server.tool(
        name="reproscope_compare_results",
        description=(
            "Load paper claims and reproduction artifacts, then use Hy3 to compare reported results with reproduced "
            "results, identify metric deltas, and explain likely causes."
        ),
    )
    async def reproscope_compare_results(
        paper_paths: Annotated[
            list[str],
            Field(min_length=1, description="Local files containing paper claims or experiment descriptions."),
        ],
        reproduction_paths: Annotated[
            list[str],
            Field(min_length=1, description="Local reproduction result files such as CSV, JSON, logs, or markdown."),
        ],
        metric_hints: Annotated[
            list[str] | None,
            Field(description="Optional metric names to prioritize, for example accuracy, F1, BLEU, latency."),
        ] = None,
        ctx: Context | None = None,
    ) -> dict[str, Any]:
        """Compare original paper claims against local reproduction evidence."""

        app = _app_context(ctx)
        result = await compare_results(
            app,
            paper_paths=paper_paths,
            reproduction_paths=reproduction_paths,
            metric_hints=metric_hints or [],
        )
        return result.model_dump(mode="json")

    @server.tool(
        name="reproscope_score_paper",
        description=(
            "Use Hy3 to produce a structured reliability and experimental-rigor score for a paper, combining "
            "paper evidence, reproduction evidence, and methodological risk factors."
        ),
    )
    async def reproscope_score_paper(
        paper_paths: Annotated[
            list[str],
            Field(min_length=1, description="Local files containing paper text, method notes, or experiment sections."),
        ],
        reproduction_paths: Annotated[
            list[str] | None,
            Field(description="Optional local reproduction evidence such as results CSVs, JSON, logs, or notes."),
        ] = None,
        rubric_focus: Annotated[
            list[str] | None,
            Field(description="Optional rubric dimensions to emphasize, such as controls, ablations, or data leakage."),
        ] = None,
        claims_artifact_path: Annotated[
            str | None,
            Field(description="Optional extract_claims.json path under REPROSCOPE_WORKSPACE."),
        ] = None,
        comparison_artifact_path: Annotated[
            str | None,
            Field(description="Optional compare_results.json path under REPROSCOPE_WORKSPACE."),
        ] = None,
        ctx: Context | None = None,
    ) -> dict[str, Any]:
        """Score paper reliability and experimental rigor using evidence-grounded Hy3 analysis."""

        app = _app_context(ctx)
        result = await score_paper(
            app,
            paper_paths=paper_paths,
            reproduction_paths=reproduction_paths or [],
            rubric_focus=rubric_focus or [],
            claims_artifact_path=claims_artifact_path,
            comparison_artifact_path=comparison_artifact_path,
        )
        return result.model_dump(mode="json")

    @server.tool(
        name="reproscope_build_evidence_graph",
        description=(
            "Read completed claim, comparison, and score artifacts, validate their source lineage, and build a "
            "deterministic Claim-Evidence-Result Graph without making another Hy3 API call."
        ),
    )
    async def reproscope_build_evidence_graph(
        claims_artifact_path: Annotated[
            str,
            Field(description="Path to an extract_claims.json artifact under REPROSCOPE_WORKSPACE."),
        ],
        comparison_artifact_path: Annotated[
            str,
            Field(description="Path to a compare_results.json artifact under REPROSCOPE_WORKSPACE."),
        ],
        score_artifact_path: Annotated[
            str,
            Field(description="Path to a reliability_score.json artifact under REPROSCOPE_WORKSPACE."),
        ],
        ctx: Context | None = None,
    ) -> dict[str, Any]:
        """Build and persist a validated evidence graph from prior analysis artifacts."""

        app = _app_context(ctx)
        result = build_evidence_graph(
            app,
            claims_artifact_path=claims_artifact_path,
            comparison_artifact_path=comparison_artifact_path,
            score_artifact_path=score_artifact_path,
        )
        return result.model_dump(mode="json")

    @server.tool(
        name="reproscope_render_report",
        description=(
            "Read completed ReproScope claim, comparison, and score JSON artifacts and render a deterministic "
            "Markdown audit report without making another Hy3 API call."
        ),
    )
    async def reproscope_render_report(
        claims_artifact_path: Annotated[
            str,
            Field(description="Path to an extract_claims.json artifact under REPROSCOPE_WORKSPACE."),
        ],
        comparison_artifact_path: Annotated[
            str,
            Field(description="Path to a compare_results.json artifact under REPROSCOPE_WORKSPACE."),
        ],
        score_artifact_path: Annotated[
            str,
            Field(description="Path to a reliability_score.json artifact under REPROSCOPE_WORKSPACE."),
        ],
        evidence_graph_artifact_path: Annotated[
            str | None,
            Field(description="Optional evidence_graph.json path under REPROSCOPE_WORKSPACE."),
        ] = None,
        title: Annotated[
            str,
            Field(min_length=1, max_length=200, description="Report title."),
        ] = "ReproScope paper reliability audit",
        ctx: Context | None = None,
    ) -> dict[str, Any]:
        """Render a final Markdown report from validated ReproScope artifacts."""

        app = _app_context(ctx)
        result = render_report(
            app,
            claims_artifact_path=claims_artifact_path,
            comparison_artifact_path=comparison_artifact_path,
            score_artifact_path=score_artifact_path,
            evidence_graph_artifact_path=evidence_graph_artifact_path,
            title=title,
        )
        return result.model_dump(mode="json")


async def extract_claims(
    app_context: Any,
    *,
    paper_paths: list[str],
    focus: str | None,
) -> ExtractClaimsResult:
    run_id = _new_run_id("claims")
    paper_bundle = load_sources(
        paper_paths,
        role="paper",
        settings=app_context.settings,
        source_id_prefix="paper",
    )
    payload = {
        "run_id": run_id,
        "focus": focus,
        "paper_sources": paper_bundle.prompt_sources(),
    }
    messages = build_structured_messages(
        task="extract_reproducibility_claims",
        instructions=(
            "Identify core empirical claims, reported metrics, datasets, baselines, ablations, environment details, "
            "and missing details that would block reproduction. Every citation must copy both source_id and one "
            "exact locator from that source's segments."
        ),
        payload=payload,
        response_model=ExtractClaimsResult,
    )
    result = await app_context.get_hy3_client().complete_structured(messages, ExtractClaimsResult)
    result.run_id = run_id
    result.sources = paper_bundle.source_references()
    _sanitize_citations(result, paper_bundle.citation_references())
    result.warnings.extend(paper_bundle.warnings)
    result.artifacts.append(_write_artifact(app_context, run_id, "extract_claims.json", result))
    return result


async def compare_results(
    app_context: Any,
    *,
    paper_paths: list[str],
    reproduction_paths: list[str],
    metric_hints: list[str],
) -> CompareReproductionResult:
    run_id = _new_run_id("compare")
    paper_bundle = load_sources(
        paper_paths,
        role="paper",
        settings=app_context.settings,
        source_id_prefix="paper",
    )
    reproduction_bundle = load_sources(
        reproduction_paths,
        role="reproduction",
        settings=app_context.settings,
        source_id_prefix="repro",
    )
    payload = {
        "run_id": run_id,
        "metric_hints": metric_hints,
        "paper_sources": paper_bundle.prompt_sources(),
        "reproduction_sources": reproduction_bundle.prompt_sources(),
    }
    messages = build_structured_messages(
        task="compare_reproduction_results",
        instructions=(
            "Map reported paper metrics to reproduction metrics when possible. For every mapped metric, copy the "
            "exact reproduction source_id and CSV column name into reproduction_source_id and reproduction_column. "
            "Return paper_value as a number on the same scale as the reproduction column. Do not calculate the "
            "reproduction aggregate or delta because the server will replace those fields locally. Explain exact "
            "matches, material differences, missing metrics, changed settings, and uncertainty. Avoid inventing "
            "numbers. Every citation must copy both source_id and one exact locator from that source's segments."
        ),
        payload=payload,
        response_model=CompareReproductionResult,
    )
    result = await app_context.get_hy3_client().complete_structured(messages, CompareReproductionResult)
    result.run_id = run_id
    result.sources = merge_sources(
        paper_bundle.source_references(),
        reproduction_bundle.source_references(),
    )
    compute_metric_differences(result, reproduction_bundle)
    _sanitize_citations(
        result,
        paper_bundle.citation_references() | reproduction_bundle.citation_references(),
    )
    result.warnings.extend([*paper_bundle.warnings, *reproduction_bundle.warnings])
    result.artifacts.append(_write_artifact(app_context, run_id, "compare_results.json", result))
    return result


async def score_paper(
    app_context: Any,
    *,
    paper_paths: list[str],
    reproduction_paths: list[str],
    rubric_focus: list[str],
    claims_artifact_path: str | None = None,
    comparison_artifact_path: str | None = None,
) -> ReliabilityScoreResult:
    run_id = _new_run_id("score")
    paper_bundle = load_sources(
        paper_paths,
        role="paper",
        settings=app_context.settings,
        source_id_prefix="paper",
    )
    reproduction_bundle = (
        load_sources(
            reproduction_paths,
            role="reproduction",
            settings=app_context.settings,
            source_id_prefix="repro",
        )
        if reproduction_paths
        else None
    )
    workspace = Workspace(app_context.settings)
    claims_context = (
        ExtractClaimsResult.model_validate(workspace.read_json_artifact(claims_artifact_path))
        if claims_artifact_path
        else None
    )
    comparison_context = (
        CompareReproductionResult.model_validate(workspace.read_json_artifact(comparison_artifact_path))
        if comparison_artifact_path
        else None
    )
    validate_score_context(
        paper_sources=paper_bundle.source_references(),
        reproduction_sources=(reproduction_bundle.source_references() if reproduction_bundle else []),
        claims=claims_context,
        comparison=comparison_context,
    )
    payload = {
        "run_id": run_id,
        "rubric_focus": rubric_focus,
        "fixed_rubric": rubric_payload(),
        "paper_sources": paper_bundle.prompt_sources(),
        "reproduction_sources": reproduction_bundle.prompt_sources() if reproduction_bundle else [],
        "prior_claim_analysis": claims_context.model_dump(mode="json") if claims_context else None,
        "prior_reproduction_comparison": (comparison_context.model_dump(mode="json") if comparison_context else None),
    }
    messages = build_structured_messages(
        task="score_paper_reliability",
        instructions=(
            "Assess every dimension in fixed_rubric using exactly its supplied name. Use assessment_status=assessed "
            "and a score from 0 to 100 only when the supplied evidence supports an assessment. Otherwise use "
            "assessment_status=insufficient_evidence and score=null; unknown is not zero. The server owns weights, "
            "so omit weight or set it to 0. rubric_focus changes narrative emphasis only. Every citation must copy "
            "both source_id and one exact locator from that source's segments; omit source_reference because the "
            "server attaches it after validation. Treat prior analyses as structured context but verify them against "
            "the supplied sources. Missing independent reproduction evidence must not be treated as agreement."
        ),
        payload=payload,
        response_model=ReliabilityScoreResult,
    )
    result = await app_context.get_hy3_client().complete_structured(messages, ReliabilityScoreResult)
    result.run_id = run_id
    result.sources = merge_sources(
        paper_bundle.source_references(),
        reproduction_bundle.source_references() if reproduction_bundle else [],
    )
    citation_references = paper_bundle.citation_references()
    if reproduction_bundle:
        citation_references.update(reproduction_bundle.citation_references())
    _sanitize_citations(result, citation_references)
    normalize_score(result, has_reproduction=bool(reproduction_bundle))
    if reproduction_bundle:
        result.warnings.extend([*paper_bundle.warnings, *reproduction_bundle.warnings])
    else:
        result.warnings.extend(paper_bundle.warnings)
    result.artifacts.append(_write_artifact(app_context, run_id, "reliability_score.json", result))
    return result


def render_report(
    app_context: Any,
    *,
    claims_artifact_path: str,
    comparison_artifact_path: str,
    score_artifact_path: str,
    title: str,
    evidence_graph_artifact_path: str | None = None,
) -> RenderReportResult:
    run_id = _new_run_id("report")
    workspace = Workspace(app_context.settings)
    claims = ExtractClaimsResult.model_validate(workspace.read_json_artifact(claims_artifact_path))
    comparison = CompareReproductionResult.model_validate(workspace.read_json_artifact(comparison_artifact_path))
    score = ReliabilityScoreResult.model_validate(workspace.read_json_artifact(score_artifact_path))
    validate_report_lineage(claims, comparison, score)
    graph = (
        BuildEvidenceGraphResult.model_validate(workspace.read_json_artifact(evidence_graph_artifact_path))
        if evidence_graph_artifact_path
        else None
    )
    if graph is not None:
        validate_graph_artifact_lineage(graph, claims, comparison, score)
        validate_evidence_graph(graph)
    markdown = render_markdown_report(
        title=title,
        claims=claims,
        comparison=comparison,
        score=score,
        graph=graph,
    )
    artifact = workspace.write_text_artifact(
        run_id,
        "reproscope_report.md",
        markdown,
        artifact_type="markdown",
    )
    return RenderReportResult(
        run_id=run_id,
        title=title,
        summary=score.summary,
        report_path=artifact.relative_path,
        source_run_ids=[claims.run_id, comparison.run_id, score.run_id],
        evidence_graph_run_id=graph.run_id if graph else None,
        sources=merge_sources(claims.sources, comparison.sources, score.sources),
        artifacts=[artifact],
    )


def build_evidence_graph(
    app_context: Any,
    *,
    claims_artifact_path: str,
    comparison_artifact_path: str,
    score_artifact_path: str,
) -> BuildEvidenceGraphResult:
    run_id = _new_run_id("graph")
    workspace = Workspace(app_context.settings)
    claims = ExtractClaimsResult.model_validate(workspace.read_json_artifact(claims_artifact_path))
    comparison = CompareReproductionResult.model_validate(workspace.read_json_artifact(comparison_artifact_path))
    score = ReliabilityScoreResult.model_validate(workspace.read_json_artifact(score_artifact_path))
    validate_report_lineage(claims, comparison, score)
    result = build_graph(run_id=run_id, claims=claims, comparison=comparison, score=score)
    result.artifacts.append(_write_artifact(app_context, run_id, "evidence_graph.json", result))
    return result


def _app_context(ctx: Context | None) -> Any:
    if ctx is None:
        raise ValueError("MCP request context is required.")
    return ctx.request_context.lifespan_context


def _new_run_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:12]}"


def _write_artifact(app_context: Any, run_id: str, name: str, result: Any) -> Any:
    workspace = Workspace(app_context.settings)
    payload = result.model_dump(mode="json", exclude={"artifacts"})
    return workspace.write_json_artifact(run_id, name, payload)


def _sanitize_citations(
    result: BaseModel,
    citation_references: dict[str, dict[str, Any]],
) -> None:
    unknown_source_ids: set[str] = set()
    unknown_locators: set[str] = set()

    def visit(model: BaseModel) -> None:
        for field_name in type(model).model_fields:
            value = getattr(model, field_name)
            if isinstance(value, list):
                sanitized: list[Any] = []
                for item in value:
                    if isinstance(item, EvidenceCitation):
                        if item.source_id not in citation_references:
                            unknown_source_ids.add(item.source_id)
                            continue
                        reference = citation_references[item.source_id].get(item.locator)
                        if reference is None:
                            unknown_locators.add(f"{item.source_id}:{item.locator}")
                            continue
                        item.source_reference = reference
                    if isinstance(item, BaseModel):
                        visit(item)
                    sanitized.append(item)
                if len(sanitized) != len(value):
                    setattr(model, field_name, sanitized)
            elif isinstance(value, BaseModel):
                visit(value)

    visit(result)
    result_types = (ExtractClaimsResult, CompareReproductionResult, ReliabilityScoreResult)
    if unknown_source_ids and isinstance(result, result_types):
        result.warnings.append(
            ToolWarning(
                code="UNKNOWN_SOURCE_CITATION",
                message="Removed citations to unknown source IDs: " + ", ".join(sorted(unknown_source_ids)),
            )
        )
    if unknown_locators and isinstance(result, result_types):
        result.warnings.append(
            ToolWarning(
                code="UNKNOWN_EVIDENCE_LOCATOR",
                message="Removed citations with unknown locators: " + ", ".join(sorted(unknown_locators)),
            )
        )
